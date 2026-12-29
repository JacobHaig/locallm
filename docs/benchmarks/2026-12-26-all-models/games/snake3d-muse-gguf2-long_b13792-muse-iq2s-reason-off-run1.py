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
        camera.position = (0, 22, 18)
        camera.look_at((0, 0, 0))
        camera.rotation = (35, 0, 0)

        # Lighting
        self.light = DirectionalLight(rotation=( -35, -45, 0), intensity=1.2)
        self.ambient = AmbientLight(color=color.rgb(0.35, 0.35, 0.35))

        # Board floor
        self.board = Entity(
            model="cube",
            scale=(GRID * CELL, 0.2, GRID * CELL),
            position=(0, -0.1, 0),
            color=color.rgb(0.15, 0.25, 0.15),
        )

        # Grid lines / border
        self.border = Entity(
            model="cube",
            scale=(GRID * CELL + 0.4, 0.4, GRID * CELL + 0.4),
            position=(0, -0.2, 0),
            color=color.rgb(0.1, 0.1, 0.1),
        )
        self.board.position.y = 0.01

        # Subtle checker tiles
        self.tiles = []
        for x in range(GRID):
            for z in range(GRID):
                if (x + z) % 2 == 0:
                    t = Entity(
                        model="cube",
                        scale=(CELL * 0.98, 0.02, CELL * 0.98),
                        position=(x - GRID / 2 + 0.5, 0.02, z - GRID / 2 + 0.5),
                        color=color.rgb(0.18, 0.32, 0.18),
                    )
                    self.tiles.append(t)

        # Score and messages
        self.score_text = Text(
            text="Score: 0",
            position=(0.35, 0.45),
            scale=1.6,
            origin=(0, 0),
            color=color.white,
        )
        self.info_text = Text(
            text="Arrow Keys / WASD to move",
            position=(0.35, 0.38),
            scale=0.9,
            origin=(0, 0),
            color=color.white,
        )
        self.game_over_text = Text(
            text="GAME OVER\nPress R to Restart",
            position=(0.5, 0.5),
            scale=2.2,
            origin=(0, 0),
            color=color.red,
            enabled=False,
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
        self.direction = (1, 0)  # x, z
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.step_interval = 0.25

        self.game_over_text.enabled = False
        self.score_text.text = "Score: 0"

        self.build_snake_entities()
        self.spawn_food()

    def build_snake_entities(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            is_head = i == 0
            e = Entity(
                model="cube",
                scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5),
                color=color.rgb(0.2, 0.9, 0.3) if is_head else color.rgb(0.1, 0.6, 0.2),
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        for e in self.food_entities:
            destroy(e)
        self.food_entities = []

        free_cells = [
            (x, z)
            for x in range(GRID)
            for z in range(GRID)
            if (x, z) not in self.snake
        ]
        if not free_cells:
            self.end_game()
            return
        pos = random.choice(free_cells)
        self.food_pos = pos
        e = Entity(
            model="cube",
            scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
            position=(pos[0] - GRID / 2 + 0.5, 0.5, pos[1] - GRID / 2 + 0.5),
            color=color.red,
        )
        self.food_entities.append(e)

    def end_game(self):
        self.game_over = True
        self.game_over_text.enabled = True

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game()
            return

        # Self collision
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            # Speed increases gradually
            self.step_interval = max(0.08, 0.25 - self.score * 0.006)
            self.spawn_food()
        else:
            self.snake.pop()

        self.build_snake_entities()

    def update(self):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.step_interval:
            self.timer = 0.0
            self.move_snake()

    def input(self, key):
        if key == "r":
            self.reset_game()
            return
        if self.game_over:
            return

        # Prevent reversing into itself
        def set_dir(dx, dz):
            if (dx, dz) == (-self.direction[0], -self.direction[1]) and len(self.snake) > 1:
                return
            self.next_direction = (dx, dz)

        if key in ("right", "d"):
            set_dir(1, 0)
        elif key in ("left", "a"):
            set_dir(-1, 0)
        elif key in ("down", "s"):
            set_dir(0, 1)
        elif key in ("up", "w"):
            set_dir(0, -1)

SnakeGame()
run()
