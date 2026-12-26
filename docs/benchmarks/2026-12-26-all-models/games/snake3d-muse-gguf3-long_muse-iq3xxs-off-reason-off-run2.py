from ursina import *
import random

GRID = 20
CELL = 1.0
START_INTERVAL = 0.35
MIN_INTERVAL = 0.08

class SnakeGame(Window):
    def __init__(self):
        super().__init__(title="3D Snake", borderless=False, vsync=True)
        self.window.borderless = False

        # Camera looking down at an angle
        camera.position = Vector(0, 22, 14)
        camera.look_at(Vector(0, 0, 0))
        camera.rotation = Vector(55, 0, 0)

        # Board base
        self.board = Entity(
            model="plane",
            scale=(GRID * CELL, GRID * CELL),
            color=color.dark_gray,
            position=Vector(0, -0.5, 0),
            origin=Vector(0, 0, 0),
        )
        # Grid lines / border
        self.border = Entity(
            model="cube",
            scale=(GRID + 1, 0.2, GRID + 1),
            color=color.red,
            position=Vector(0, -0.45, 0),
        )
        # Make border look like a frame by using a slightly larger flat base under board
        self.floor = Entity(
            model="plane",
            scale=(GRID + 2, GRID + 2),
            color=color.black,
            position=Vector(0, -0.51, 0),
        )

        # UI
        self.score_text = Text(
            text="Score: 0",
            position=(-0.85, 0.85),
            scale=1.2,
            background=False,
        )
        self.info_text = Text(
            text="Arrows / WASD to move  |  R to restart",
            position=(-0.85, 0.72),
            scale=0.7,
        )
        self.game_over_text = Text(
            text="GAME OVER\nPress R to restart",
            position=(0, 0),
            scale=2.0,
            color=color.red,
            enabled=False,
        )

        self.reset_game()
        self.update()

    def cell_to_pos(self, cell):
        x, z = cell
        return Vector(x - (GRID - 1) / 2.0, 0, z - (GRID - 1) / 2.0)

    def reset_game(self):
        # Remove old snake and food entities
        for seg in getattr(self, "snake_entities", []):
            destroy(seg)
        if getattr(self, "food_entity", None):
            destroy(self.food_entity)
        self.snake_entities = []
        self.food_entity = None

        # Start in middle, moving right
        start = (GRID // 2, GRID // 2)
        self.snake = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.interval = START_INTERVAL

        for cell in self.snake:
            head = len(self.snake_entities) == 0
            seg = Entity(
                model="cube",
                scale=CELL * 0.9,
                color=color.green if head else color.lime,
                position=self.cell_to_pos(cell),
            )
            self.snake_entities.append(seg)

        self.spawn_food()
        self.game_over_text.enabled = False
        self.score_text.text = f"Score: {self.score}"
        self.info_text.text = "Arrows / WASD to move  |  R to restart"

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free_cells:
            self.end_game()
            return
        cell = random.choice(free_cells)
        self.food_cell = cell
        self.food_entity = Entity(
            model="cube",
            scale=CELL * 0.7,
            color=color.red,
            position=self.cell_to_pos(cell),
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text.enabled = True
        self.info_text.text = "Game Over! Press R to restart"

    def step(self):
        if self.game_over:
            return
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game()
            return

        # Self collision (allow moving into tail cell that will vacate, unless eating)
        eating = new_head == self.food_cell
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if eating:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            # Speed increases gradually
            self.interval = max(MIN_INTERVAL, START_INTERVAL - self.score * 0.012)
            # Grow: add a new segment entity at the new head position
            new_seg = Entity(
                model="cube",
                scale=CELL * 0.9,
                color=color.lime,
                position=self.cell_to_pos(new_head),
            )
            self.snake_entities.append(new_seg)
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            self.snake.pop()

        # Update all segment positions (head is green, rest lime)
        for i, cell in enumerate(self.snake):
            seg = self.snake_entities[i]
            seg.position = self.cell_to_pos(cell)
            seg.color = color.green if i == 0 else color.lime

    def update(self):
        if not self.game_over:
            self.move_timer += time.dt
            if self.move_timer >= self.interval:
                self.move_timer = 0.0
                self.step()
        # Slight food pulse animation
        if self.food_entity and not self.game_over:
            s = 0.7 + 0.1 * sin(time.time * 6)
            self.food_entity.scale = (s, s, s)

    def key_down(self, key):
        if key == "r":
            self.reset_game()
            return
        if self.game_over:
            return

        # Prevent reversing into itself
        def try_set(d):
            if d != (-self.direction[0], -self.direction[1]):
                self.next_direction = d

        if key == "up" or key == "w":
            try_set((0, -1))
        elif key == "down" or key == "s":
            try_set((0, 1))
        elif key == "left" or key == "a":
            try_set((-1, 0))
        elif key == "right" or key == "d":
            try_set((1, 0))

SnakeGame().run()
