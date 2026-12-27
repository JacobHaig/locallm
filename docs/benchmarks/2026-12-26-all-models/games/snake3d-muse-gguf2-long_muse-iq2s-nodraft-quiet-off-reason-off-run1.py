import random
from ursina import *

GRID = 20
CELL = 1.0

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.title = "3D Snake"
        self.window.title = "3D Snake"

        # Camera looking down at an angle
        camera.position = (0, 22, 22)
        camera.look_at((0, 0, 0))
        camera.rotation = (0, 0, 0)

        # Lighting / background
        self.editor_camera_enabled = False
        self.ambient_light = 0.6

        # Board base
        self.board = Entity(
            model="cube",
            scale=(GRID * CELL, 0.5, GRID * CELL),
            position=(0, -0.5, 0),
            color=color.rgb(30, 60, 30),
        )

        # Grid lines / border
        self.border_entities = []
        for i in range(GRID + 1):
            # X lines
            self.border_entities.append(Entity(
                model="cube",
                scale=(GRID * CELL, 0.1, 0.1),
                position=(-GRID / 2 + i * CELL, 0.05, -GRID / 2),
                color=color.rgb(120, 180, 120),
            ))
            self.border_entities.append(Entity(
                model="cube",
                scale=(GRID * CELL, 0.1, 0.1),
                position=(-GRID / 2 + i * CELL, 0.05, GRID / 2 - 0.1),
                color=color.rgb(120, 180, 120),
            ))
            # Z lines
            self.border_entities.append(Entity(
                model="cube",
                scale=(0.1, 0.1, GRID * CELL),
                position=(-GRID / 2, 0.05, -GRID / 2 + i * CELL),
                color=color.rgb(120, 180, 120),
            ))
            self.border_entities.append(Entity(
                model="cube",
                scale=(0.1, 0.1, GRID * CELL),
                position=(GRID / 2 - 0.1, 0.05, -GRID / 2 + i * CELL),
                color=color.rgb(120, 180, 120),
            ))

        # UI
        self.score_text = Text(
            text="Score: 0",
            position=(0.35, 0.45),
            scale=1.2,
            origin=(0, 0),
            color=color.white,
        )
        self.info_text = Text(
            text="Arrows / WASD to move  |  R to restart",
            position=(0.35, 0.38),
            scale=0.7,
            origin=(0, 0),
            color=color.white,
        )
        self.game_over_text = Text(
            text="",
            position=(0.5, 0.5),
            scale=2.0,
            origin=(0, 0),
            color=color.red,
        )

        self.reset_game()

    def reset_game(self):
        # Remove old snake / food entities
        for e in getattr(self, "snake_entities", []):
            destroy(e)
        for e in getattr(self, "food_entities", []):
            destroy(e)
        self.snake_entities = []
        self.food_entities = []

        self.snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)  # x, z grid direction
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.step_interval = 0.25

        self.update_score_text()
        self.game_over_text.text = ""
        self.spawn_food()
        self.refresh_snake()

    def update_score_text(self):
        self.score_text.text = f"Score: {self.score}"

    def grid_to_world(self, gx, gz):
        return ((gx - GRID / 2 + 0.5) * CELL, 0.5, (gz - GRID / 2 + 0.5) * CELL)

    def refresh_snake(self):
        # Remove old
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (gx, gz) in enumerate(self.snake):
            x, y, z = self.grid_to_world(gx, gz)
            col = color.rgb(0, 255, 0) if i == 0 else color.rgb(0, 180, 80)
            e = Entity(
                model="cube",
                scale=(0.9, 0.9, 0.9),
                position=(x, y, z),
                color=col,
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        for e in self.food_entities:
            destroy(e)
        self.food_entities = []

        free_cells = [
            (x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake
        ]
        if not free_cells:
            self.game_over = True
            self.game_over_text.text = "YOU WIN!"
            return

        pos = random.choice(free_cells)
        self.food_pos = pos
        x, y, z = self.grid_to_world(*pos)
        e = Entity(
            model="cube",
            scale=(0.8, 0.8, 0.8),
            position=(x, y, z),
            color=color.rgb(255, 40, 40),
        )
        self.food_entities.append(e)

    def set_direction(self, dx, dz):
        # Prevent reversing into itself
        if len(self.snake) > 1 and (dx, dz) == (-self.direction[0], -self.direction[1]):
            return
        self.next_direction = (dx, dz)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over = True
            self.game_over_text.text = "GAME OVER!\nPress R to restart"
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            self.game_over_text.text = "GAME OVER!\nPress R to restart"
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.update_score_text()
            # Speed increases gradually
            self.step_interval = max(0.08, 0.25 - self.score * 0.006)
            self.spawn_food()
        else:
            self.snake.pop()

        self.refresh_snake()

    def update(self):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.step_interval:
            self.timer = 0.0
            self.step()

    def input(self, key):
        if key == 'r':
            self.reset_game()
            return
        if self.game_over:
            return

        # Arrow keys
        if key == 'up' or key == 'w':
            self.set_direction(0, -1)
        elif key == 'down' or key == 's':
            self.set_direction(0, 1)
        elif key == 'left' or key == 'a':
            self.set_direction(-1, 0)
        elif key == 'right' or key == 'd':
            self.set_direction(1, 0)

game = SnakeGame()
run()
