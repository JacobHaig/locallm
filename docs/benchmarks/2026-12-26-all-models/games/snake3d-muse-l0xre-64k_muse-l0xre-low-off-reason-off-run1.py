from ursina import Ursina, Entity, Text, camera, application, color
import random

GRID = 20
CELL = 1.0
HALF = GRID // 2

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.window.title = "3D Snake"
        self.window.fullscreen = False
        self.window.exit_on_escape = True

        camera.position = (0, 30, -22)
        camera.look_at((0, 0, 0))

        self.board = Entity(
            model="box",
            scale=(GRID, 1, GRID),
            position=(0, -0.5, 0),
            color=color.dark_gray,
            unlit=True,
        )

        self.score_text = Text(
            value="Score: 0",
            position=(0.5, 0.92),
            scale=1.2,
            color=color.white,
            parent=camera,
        )
        self.message_text = Text(
            value="",
            position=(0.5, 0.5),
            scale=2.0,
            color=color.red,
            parent=camera,
        )
        self.info_text = Text(
            value="Arrow Keys / WASD to move  |  R to restart",
            position=(0.5, 0.08),
            scale=0.8,
            color=color.white,
            parent=camera,
        )

        self.reset()

    def world_pos(self, gx, gz):
        return (gx - HALF + 0.5, 0.5, gz - HALF + 0.5)

    def reset(self):
        for e in self.snake_entities:
            e.destroy()
        if self.food_entity:
            self.food_entity.destroy()

        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.pending_direction = (0, 1)
        self.score = 0
        self.alive = True
        self.step_time = 0.0
        self.interval = 0.35
        self.snake_entities = []
        self.food_entity = None

        self.build_snake()
        self.spawn_food()
        self.update_score()
        self.message_text.value = ""

    def build_snake(self):
        for e in self.snake_entities:
            e.destroy()
        self.snake_entities = []
        for i, (gx, gz) in enumerate(self.snake):
            x, y, z = self.world_pos(gx, gz)
            self.snake_entities.append(
                Entity(
                    model="cube",
                    scale=(CELL, CELL, CELL),
                    position=(x, y, z),
                    color=color.lime if i == 0 else color.green,
                    unlit=True,
                )
            )

    def spawn_food(self):
        free = [
            (x, z)
            for x in range(GRID)
            for z in range(GRID)
            if (x, z) not in self.snake
        ]
        if not free:
            self.game_over()
            return
        gx, gz = random.choice(free)
        x, y, z = self.world_pos(gx, gz)
        self.food_entity = Entity(
            model="cube",
            scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
            position=(x, y, z),
            color=color.red,
            unlit=True,
        )
        self.food_pos = (gx, gz)

    def update_score(self):
        self.score_text.value = f"Score: {self.score}"

    def game_over(self):
        self.alive = False
        self.message_text.value = "GAME OVER! Press R to restart"
        self.message_text.color = color.red

    def step(self):
        if not self.alive:
            return
        self.direction = self.pending_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        if (
            new_head[0] < 0
            or new_head[0] >= GRID
            or new_head[1] < 0
            or new_head[1] >= GRID
            or new_head in self.snake
        ):
            self.game_over()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.interval = max(0.12, self.interval * 0.92)
            self.update_score()
            self.spawn_food()
        else:
            self.snake.pop()

        self.build_snake()

    def update(self):
        if not self.alive:
            return
        self.step_time += application.dt
        if self.step_time >= self.interval:
            self.step_time = 0.0
            self.step()

    def input(self, key):
        if key == "r":
            self.reset()
            return
        if not self.alive:
            return
        if key in ("up", "w"):
            if self.direction != (0, -1):
                self.pending_direction = (0, 1)
        elif key in ("down", "s"):
            if self.direction != (0, 1):
                self.pending_direction = (0, -1)
        elif key in ("left", "a"):
            if self.direction != (1, 0):
                self.pending_direction = (-1, 0)
        elif key in ("right", "d"):
            if self.direction != (-1, 0):
                self.pending_direction = (1, 0)

app = SnakeGame()
app.run()
