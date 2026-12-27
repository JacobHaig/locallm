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

        # Board base
        self.board = Entity(
            model="cube",
            scale=(GRID * CELL, 0.5, GRID * CELL),
            position=(GRID / 2 - 0.5, -0.5, GRID / 2 - 0.5),
            color=color.rgb(30, 30, 40),
        )

        # Grid lines / border
        for i in range(GRID + 1):
            Entity(
                model="cube",
                scale=(GRID * CELL, 0.1, 0.1),
                position=(GRID / 2 - 0.5, 0.05, i - 0.5),
                color=color.rgb(60, 60, 80),
            )
            Entity(
                model="cube",
                scale=(0.1, 0.1, GRID * CELL),
                position=(i - 0.5, 0.05, GRID / 2 - 0.5),
                color=color.rgb(60, 60, 80),
            )

        # UI
        self.score_text = Text(
            text="Score: 0",
            position=(-0.85, 0.85),
            scale=1.2,
            origin=(-1, 1),
            color=color.white,
        )
        self.message_text = Text(
            text="Use Arrow Keys or WASD to move",
            position=(0, 0.75),
            scale=0.8,
            origin=(0, 1),
            color=color.white,
        )
        self.game_over_text = Text(
            text="",
            position=(0, 0.3),
            scale=2.0,
            origin=(0, 0),
            color=color.red,
        )

        self.reset_game()

    def reset_game(self):
        # Remove old snake segments and food
        for seg in getattr(self, "segments", []):
            destroy(seg)
        if hasattr(self, "food") and self.food:
            destroy(self.food)

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.interval = 0.25

        self.segments = []
        for i, (x, z) in enumerate(self.snake):
            seg = Entity(
                model="cube",
                scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=(x, 0.5, z),
                color=color.rgb(0, 200, 80) if i == 0 else color.rgb(0, 150, 60),
            )
            self.segments.append(seg)

        self.spawn_food()
        self.update_ui()

    def spawn_food(self):
        free_cells = [
            (x, z)
            for x in range(GRID)
            for z in range(GRID)
            if (x, z) not in self.snake
        ]
        if not free_cells:
            self.game_over = True
            self.game_over_text.text = "YOU WIN!"
            return
        x, z = random.choice(free_cells)
        self.food_pos = (x, z)
        self.food = Entity(
            model="cube",
            scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
            position=(x, 0.5, z),
            color=color.rgb(255, 60, 60),
        )

    def update_ui(self):
        self.score_text.text = f"Score: {self.score}"
        if self.game_over:
            self.game_over_text.text = "GAME OVER! Press R to restart"
        else:
            self.game_over_text.text = ""

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over = True
            self.update_ui()
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            self.update_ui()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            # Speed increases gradually
            self.interval = max(0.08, 0.25 - self.score * 0.006)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()

        # Update segment entities
        while len(self.segments) < len(self.snake):
            seg = Entity(
                model="cube",
                scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=(0, 0.5, 0),
                color=color.rgb(0, 150, 60),
            )
            self.segments.append(seg)

        for i, (x, z) in enumerate(self.snake):
            seg = self.segments[i]
            seg.position = (x, 0.5, z)
            seg.color = color.rgb(0, 200, 80) if i == 0 else color.rgb(0, 150, 60)

        self.update_ui()

    def update(self):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.move_snake()

    def input(self, key):
        if key == "r":
            self.reset_game()
            return
        if self.game_over:
            return

        # Prevent reversing into itself
        opposite = (-self.direction[0], -self.direction[1])

        if key in ("right", "d") and (1, 0) != opposite:
            self.next_direction = (1, 0)
        elif key in ("left", "a") and (-1, 0) != opposite:
            self.next_direction = (-1, 0)
        elif key in ("down", "s") and (0, 1) != opposite:
            self.next_direction = (0, 1)
        elif key in ("up", "w") and (0, -1) != opposite:
            self.next_direction = (0, -1)

SnakeGame()
