from ursina import *
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_INTERVAL = 0.22
MIN_INTERVAL = 0.07

app = Ursina(title="3D Snake", borderless=False)

# Camera looking down at an angle
camera.position = vec3(0, 21, -13)
camera.rotation = vec3(55, 0, 0)
camera.look_at(vec3(0, 0, 0))

# Board floor
Entity(
    model="plane",
    scale=vec3(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    color=color.rgb(35, 38, 45),
    y=-0.51,
)

# Checkerboard tiles for the grid
tiles = []
for gx in range(GRID_SIZE):
    for gy in range(GRID_SIZE):
        shade = (gx + gy) % 2
        tile = Entity(
            model="cube",
            scale=vec3(CELL_SIZE * 0.98, 0.1, CELL_SIZE * 0.98),
            color=color.rgb(52, 58, 68) if shade == 0 else color.rgb(43, 48, 57),
            y=-0.45,
        )
        tile.position = vec3(
            (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
            -0.45,
            (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
        )
        tiles.append(tile)

# Walls
wall_color = color.rgb(210, 80, 60)
Entity(model="cube", scale=vec3(GRID_SIZE + 2, 1.2, 1), color=wall_color,
       position=vec3(0, 0.1, -GRID_SIZE / 2 - 0.5))
Entity(model="cube", scale=vec3(GRID_SIZE + 2, 1.2, 1), color=wall_color,
       position=vec3(0, 0.1, GRID_SIZE / 2 + 0.5))
Entity(model="cube", scale=vec3(1, 1.2, GRID_SIZE + 2), color=wall_color,
       position=vec3(-GRID_SIZE / 2 - 0.5, 0.1, 0))
Entity(model="cube", scale=vec3(1, 1.2, GRID_SIZE + 2), color=wall_color,
       position=vec3(GRID_SIZE / 2 + 0.5, 0.1, 0))


def grid_to_world(gx, gy):
    return vec3(
        (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
        0.5,
        (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
    )


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.snake_entities = []
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.food_pos = (0, 0)
        self.score = 0
        self.playing = False
        self.game_over = False
        self.timer = 0.0
        self.move_interval = INITIAL_INTERVAL

        self.food = Entity(
            model="cube",
            scale=vec3(0.75, 0.75, 0.75),
            color=color.rgb(255, 60, 60),
            y=0.5,
        )

        self.score_text = Text(
            text="Score: 0",
            scale=2.2,
            position=vec2(-0.88, 0.9),
            origin=vec2(-1, 1),
            color=color.white,
        )
        self.speed_text = Text(
            text="",
            scale=1.6,
            position=vec2(-0.88, 0.75),
            origin=vec2(-1, 1),
            color=color.rgb(180, 255, 180),
        )
        self.game_over_text = Text(
            text="GAME OVER\nPress R to Restart",
            scale=3.0,
            position=vec2(0, 0),
            origin=vec2(0, 0),
            color=color.rgb(255, 80, 80),
            visible=False,
        )
        self.title_text = Text(
            text="SNAKE",
            scale=2.0,
            position=vec2(0.88, 0.9),
            origin=vec2(1, 1),
            color=color.rgb(120, 255, 140),
        )

        self.reset_game()

    def reset_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.timer = 0.0
        self.move_interval = INITIAL_INTERVAL
        self.playing = True
        self.game_over = False

        self.spawn_food()
        self.sync_snake_visuals()
        self.score_text.text = "Score: 0"
        self.speed_text.text = ""
        self.game_over_text.visible = False

    def spawn_food(self):
        while True:
            pos = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
            if pos not in self.snake:
                self.food_pos = pos
                break
        self.food.position = grid_to_world(*self.food_pos)

    def sync_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            seg = Entity(
                model="cube",
                scale=vec3(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(60, 220, 90),
                y=0.5,
            )
            self.snake_entities.append(seg)
        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())
        for i, pos in enumerate(self.snake):
            ent = self.snake_entities[i]
            ent.position = grid_to_world(*pos)
            if i == 0:
                ent.color = color.rgb(140, 255, 120)
                ent.scale = vec3(CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
            else:
                ent.color = color.rgb(45, 190, 75)
                ent.scale = vec3(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)

    def step(self):
        self.direction = self.pending_direction
        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.end_game()
            return

        ate_food = new_head == self.food_pos

        # Self collision (ignore tail if it will move away and no food eaten)
        body_to_check = self.snake if ate_food else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if ate_food:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            self.move_interval = max(MIN_INTERVAL, INITIAL_INTERVAL - self.score * 0.008)
            self.speed_text.text = f"Speed: {1.0 / self.move_interval:.1f} steps/s"
            self.spawn_food()
        else:
            self.snake.pop()

        self.sync_snake_visuals()

    def end_game(self):
        self.playing = False
        self.game_over = True
        self.game_over_text.text = f"GAME OVER\nScore: {self.score}\nPress R to Restart"
        self.game_over_text.visible = True

    def input(self, key):
        if key == "r":
            self.reset_game()
            return
        if not self.playing:
            return

        new_dir = None
        if key in ("right", "d"):
            new_dir = (1, 0)
        elif key in ("left", "a"):
            new_dir = (-1, 0)
        elif key in ("up", "w"):
            new_dir = (0, -1)
        elif key in ("down", "s"):
            new_dir = (0, 1)

        if new_dir is not None:
            # Prevent reversing into itself (based on direction applied last step)
            if new_dir != (-self.direction[0], -self.direction[1]):
                # Also prevent reversing relative to pending direction if queued
                if new_dir != (-self.pending_direction[0], -self.pending_direction[1]) or self.pending_direction == self.direction:
                    self.pending_direction = new_dir

    def update(self):
        if self.food:
            self.food.rotation_y += dt * 120
            self.food.scale = vec3(0.75, 0.75 + sin(time.time * 4) * 0.08, 0.75)
        if not self.playing:
            return
        self.timer += dt
        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()


game = SnakeGame()
app.run()
