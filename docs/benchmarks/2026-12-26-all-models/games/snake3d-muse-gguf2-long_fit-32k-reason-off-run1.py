import random
from ursina import Ursina, Entity, Camera, Text, Vec3, color

GRID = 20
CELL = 1.0

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.title = "3D Snake"
        self.window.title = "3D Snake"

        # Camera looking down at an angle
        Camera.position = Vec3(0, 22, 22)
        Camera.look_at(Vec3(0, 0, 0))
        Camera.rotation = Vec3(0, 0, 0)

        # Board base
        self.board = Entity(
            model="cube",
            scale=Vec3(GRID * CELL, 0.2, GRID * CELL),
            position=Vec3(0, -0.1, 0),
            color=color.rgb(0.15, 0.25, 0.15),
        )

        # Grid lines / border
        self.border = Entity(
            model="cube",
            scale=Vec3(GRID * CELL + 0.4, 0.3, GRID * CELL + 0.4),
            position=Vec3(0, -0.15, 0),
            color=color.rgb(0.05, 0.05, 0.05),
        )
        self.border.scale_y = 0.1

        # Score / status text
        self.score_text = Text(
            text="Score: 0",
            position=Vec3(-0.85, 0.85, -0.9),
            scale=1.6,
            origin=(-1, 1),
            color=color.white,
        )
        self.status_text = Text(
            text="Use Arrow Keys or WASD to move",
            position=Vec3(-0.85, 0.75, -0.9),
            scale=1.0,
            origin=(-1, 1),
            color=color.white,
        )
        self.game_over_text = Text(
            text="",
            position=Vec3(0, 0.3, -0.9),
            scale=2.5,
            origin=(0, 0),
            color=color.red,
        )

        self.reset_game()

    def cell_to_world(self, cell):
        x, z = cell
        return Vec3((x - (GRID - 1) / 2.0) * CELL, 0.5, (z - (GRID - 1) / 2.0) * CELL)

    def reset_game(self):
        self.snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.step_interval = 0.25

        # Remove old segment entities
        for e in getattr(self, "segment_entities", []):
            e.destroy()
        self.segment_entities = []

        for cell in self.snake:
            e = Entity(
                model="cube",
                scale=Vec3(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=self.cell_to_world(cell),
                color=color.rgb(0.2, 0.9, 0.3),
            )
            self.segment_entities.append(e)

        self.spawn_food()
        self.update_score_text()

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
        self.food_cell = random.choice(free_cells)
        if hasattr(self, "food_entity") and self.food_entity:
            self.food_entity.destroy()
        self.food_entity = Entity(
            model="cube",
            scale=Vec3(CELL * 0.8, CELL * 0.8, CELL * 0.8),
            position=self.cell_to_world(self.food_cell),
            color=color.rgb(1.0, 0.2, 0.2),
        )

    def update_score_text(self):
        self.score_text.text = f"Score: {self.score}"

    def set_direction(self, new_dir):
        # Prevent reversing into itself
        if len(self.snake) > 1 and new_dir == (-self.direction[0], -self.direction[1]):
            return
        if new_dir != self.direction:
            self.next_direction = new_dir

    def input(self, key):
        if key == "r" and self.game_over:
            self.game_over_text.text = ""
            self.reset_game()
            return
        if self.game_over:
            return
        if key in ("up", "w"):
            self.set_direction((0, -1))
        elif key in ("down", "s"):
            self.set_direction((0, 1))
        elif key in ("left", "a"):
            self.set_direction((-1, 0))
        elif key in ("right", "d"):
            self.set_direction((1, 0))

    def update(self):
        if self.game_over:
            return

        self.timer += dt
        if self.timer < self.step_interval:
            return
        self.timer = 0.0

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over = True
            self.game_over_text.text = "GAME OVER! Press R to restart"
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            self.game_over_text.text = "GAME OVER! Press R to restart"
            return

        self.snake.insert(0, new_head)

        ate_food = new_head == self.food_cell
        if ate_food:
            self.score += 1
            self.update_score_text()
            # Speed increases gradually
            self.step_interval = max(0.08, 0.25 - self.score * 0.008)
            self.spawn_food()
            # Grow: do not remove tail
            new_segment = Entity(
                model="cube",
                scale=Vec3(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=self.cell_to_world(self.snake[-1]),
                color=color.rgb(0.2, 0.9, 0.3),
            )
            self.segment_entities.append(new_segment)
        else:
            self.snake.pop()

        # Update segment positions
        for i, cell in enumerate(self.snake):
            if i < len(self.segment_entities):
                self.segment_entities[i].position = self.cell_to_world(cell)
                # Head is brighter
                if i == 0:
                    self.segment_entities[i].color = color.rgb(0.3, 1.0, 0.4)
                else:
                    self.segment_entities[i].color = color.rgb(0.2, 0.9, 0.3)

SnakeGame()
