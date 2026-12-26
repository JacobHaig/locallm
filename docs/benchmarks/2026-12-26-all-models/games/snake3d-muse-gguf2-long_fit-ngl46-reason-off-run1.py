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
        self.camera.position = (0, 22, 22)
        self.camera.look_at((0, 0, 0))
        self.camera.rotation = (35, 0, 0)

        # Board floor
        self.floor = Entity(
            model="cube",
            scale=(GRID * CELL, 1, GRID * CELL),
            position=(0, -0.5, 0),
            color=color.rgb(30, 60, 30),
        )

        # Grid cells (visual)
        self.cells = []
        for x in range(GRID):
            for z in range(GRID):
                e = Entity(
                    model="cube",
                    scale=(0.9, 0.1, 0.9),
                    position=(x - GRID / 2 + 0.5, 0.05, z - GRID / 2 + 0.5),
                    color=color.rgb(45, 90, 45) if (x + z) % 2 == 0 else color.rgb(35, 75, 35),
                )
                self.cells.append(e)

        # Walls
        wall_color = color.rgb(120, 120, 120)
        self.walls = [
            Entity(model="cube", scale=(GRID + 2, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wall_color),
            Entity(model="cube", scale=(GRID + 2, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=wall_color),
            Entity(model="cube", scale=(1, 1, GRID + 2), position=(-GRID / 2 - 0.5, 0.5, 0), color=wall_color),
            Entity(model="cube", scale=(1, 1, GRID + 2), position=(GRID / 2 + 0.5, 0.5, 0), color=wall_color),
        ]

        # Food
        self.food = Entity(
            model="cube",
            scale=(0.8, 0.8, 0.8),
            position=(0, 0.4, 0),
            color=color.rgb(255, 40, 40),
        )

        # UI
        self.score_text = Text(
            text="Score: 0",
            position=(0.5, 0.92),
            scale=1.2,
            origin=(0.5, 0.5),
            color=color.white,
        )
        self.game_over_text = Text(
            text="GAME OVER\nPress R to Restart",
            position=(0.5, 0.5),
            scale=2.0,
            origin=(0.5, 0.5),
            color=color.red,
            visible=False,
        )
        self.help_text = Text(
            text="Arrows / WASD to move",
            position=(0.5, 0.85),
            scale=0.7,
            origin=(0.5, 0.5),
            color=color.white,
        )

        self.reset_game()

    def reset_game(self):
        self.snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.step_interval = 0.25
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.visible = False
        self.update_score()
        self.spawn_food()
        self.refresh_snake_entities()

    def update_score(self):
        self.score_text.text = f"Score: {self.score}"

    def world_pos(self, cell):
        x, z = cell
        return (x - GRID / 2 + 0.5, 0.4, z - GRID / 2 + 0.5)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.game_over = True
            self.game_over_text.visible = True
            return
        pos = random.choice(free)
        self.food.position = self.world_pos(pos)
        self.food_pos = pos

    def refresh_snake_entities(self):
        # Remove old entities
        for e in getattr(self, "snake_entities", []):
            destroy(e)
        self.snake_entities = []
        for i, cell in enumerate(self.snake):
            is_head = i == 0
            e = Entity(
                model="cube",
                scale=(0.9, 0.9, 0.9),
                position=self.world_pos(cell),
                color=color.rgb(0, 255, 0) if is_head else color.rgb(0, 180, 80),
            )
            self.snake_entities.append(e)

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over = True
            self.game_over_text.visible = True
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            self.game_over_text.visible = True
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.update_score()
            self.step_interval = max(0.08, self.step_interval - 0.005)
            self.spawn_food()
        else:
            self.snake.pop()

        self.refresh_snake_entities()

    def update(self):
        if input.key_down('r') or input.key_down('R'):
            self.reset_game()
            return
        if self.game_over:
            return

        # Steering: arrows and WASD
        # Prevent reversing into itself
        if input.key_down('up') or input.key_down('w'):
            if self.direction != (0, 1):
                self.next_direction = (0, 1)
        elif input.key_down('down') or input.key_down('s'):
            if self.direction != (0, -1):
                self.next_direction = (0, -1)
        elif input.key_down('left') or input.key_down('a'):
            if self.direction != (1, 0):
                self.next_direction = (-1, 0)
        elif input.key_down('right') or input.key_down('d'):
            if self.direction != (-1, 0):
                self.next_direction = (1, 0)

        self.timer += dt
        if self.timer >= self.step_interval:
            self.timer = 0.0
            self.move_snake()

SnakeGame()
run()
