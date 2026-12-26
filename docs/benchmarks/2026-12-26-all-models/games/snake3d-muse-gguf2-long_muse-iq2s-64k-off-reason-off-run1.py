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
        self.border = Entity(
            model="cube",
            scale=(GRID * CELL + 1, 0.6, GRID * CELL + 1),
            position=(GRID / 2 - 0.5, -0.55, GRID / 2 - 0.5),
            color=color.rgb(120, 120, 140),
        )
        self.board.position.y = -0.4

        # Score and messages
        self.score_text = Text(
            text="Score: 0",
            position=(0.35, 0.45),
            scale=1.2,
            origin=(0, 0),
            color=color.white,
        )
        self.info_text = Text(
            text="Arrow Keys / WASD to move",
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
        for seg in getattr(self, "segments", []):
            destroy(seg)
        if hasattr(self, "food") and self.food:
            destroy(self.food)

        self.segments = []
        self.positions = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.step_interval = 0.25

        for (x, z) in self.positions:
            seg = Entity(
                model="cube",
                scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=(x, 0.5, z),
                color=color.rgb(50, 200, 80),
            )
            self.segments.append(seg)

        self.spawn_food()
        self.update_score_text()
        self.game_over_text.text = ""

    def spawn_food(self):
        free_cells = [
            (x, z)
            for x in range(GRID)
            for z in range(GRID)
            if (x, z) not in self.positions
        ]
        if not free_cells:
            self.game_over = True
            self.game_over_text.text = "YOU WIN!"
            return
        x, z = random.choice(free_cells)
        self.food_pos = (x, z)
        self.food = Entity(
            model="cube",
            scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
            position=(x, 0.5, z),
            color=color.rgb(220, 40, 40),
        )

    def update_score_text(self):
        self.score_text.text = f"Score: {self.score}"

    def set_direction(self, dx, dz):
        if self.game_over:
            return
        # Prevent reversing into itself
        if len(self.positions) > 1 and (dx, dz) == (-self.direction[0], -self.direction[1]):
            return
        self.next_direction = (dx, dz)

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.positions[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.do_game_over()
            return

        # Self collision
        if new_head in self.positions:
            self.do_game_over()
            return

        ate_food = new_head == self.food_pos

        self.positions.insert(0, new_head)
        head_seg = Entity(
            model="cube",
            scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
            position=(new_head[0], 0.5, new_head[1]),
            color=color.rgb(50, 200, 80),
        )
        self.segments.insert(0, head_seg)

        if ate_food:
            self.score += 1
            self.update_score_text()
            # Speed increases gradually
            self.step_interval = max(0.08, 0.25 - self.score * 0.006)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            tail_seg = self.segments.pop()
            destroy(tail_seg)
            self.positions.pop()

    def do_game_over(self):
        self.game_over = True
        self.game_over_text.text = "GAME OVER!\nPress R to Restart"

    def update(self):
        if input.key_down('right') or input.key_down('d'):
            self.set_direction(1, 0)
        elif input.key_down('left') or input.key_down('a'):
            self.set_direction(-1, 0)
        elif input.key_down('up') or input.key_down('w'):
            self.set_direction(0, -1)
        elif input.key_down('down') or input.key_down('s'):
            self.set_direction(0, 1)
        elif input.key_down('r'):
            self.reset_game()

        if self.game_over:
            return

        self.timer += dt
        if self.timer >= self.step_interval:
            self.timer = 0.0
            self.move_snake()

        # Animate food slightly
        if hasattr(self, "food") and self.food:
            self.food.position.y = 0.5 + sin(time.time * 4) * 0.15

game = SnakeGame()
run()
