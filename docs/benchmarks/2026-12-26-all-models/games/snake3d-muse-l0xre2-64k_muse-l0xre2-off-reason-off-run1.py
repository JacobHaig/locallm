from ursina import *
from ursina import color
import random

GRID_SIZE = 20
CELL_SIZE = 1
BOARD_OFFSET = (GRID_SIZE - 1) / 2

class SnakeSegment(Entity):
    def __init__(self, position, color=color.green):
        super().__init__(
            position=position,
            model='cube',
            scale=CELL_SIZE * 0.9,
            color=color,
            collider='box'
        )

class Food(Entity):
    def __init__(self, position):
        super().__init__(
            position=position,
            model='cube',
            scale=CELL_SIZE * 0.7,
            color=color.red,
            collider='box'
        )
        self.animate_rotation(y=360, duration=1, loop=True)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old entities
        for e in list(scene.entities):
            if isinstance(e, (SnakeSegment, Food)):
                destroy(e)

        self.snake = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = 0.35  # seconds, decreases over time
        self.min_interval = 0.12

        # Start in center, length 3
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            x = start_x - i
            y = start_y
            self.snake.append((x, y))
            self.create_segment(x, y, color.green if i != 0 else color.lime)

        self.spawn_food()

    def create_segment(self, x, y, col):
        pos = (x - BOARD_OFFSET, 0.5, y - BOARD_OFFSET)
        seg = SnakeSegment(pos, color=col)
        return seg

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free_cells:
            return
        x, y = random.choice(free_cells)
        self.food_pos = (x, y)
        pos = (x - BOARD_OFFSET, 0.5, y - BOARD_OFFSET)
        if hasattr(self, 'food') and self.food:
            destroy(self.food)
        self.food = Food(pos)

    def update_snake_visuals(self):
        # Remove all segment entities and recreate in order
        for e in list(scene.entities):
            if isinstance(e, SnakeSegment):
                destroy(e)
        for i, (x, y) in enumerate(self.snake):
            col = color.lime if i == 0 else color.green
            self.create_segment(x, y, col)

    def move_snake(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.game_over = True
            return

        # Self collision (check against body excluding tail that will move, unless eating)
        eating = (new_head == self.food_pos)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        if eating:
            self.score += 10
            # Speed up gradually
            self.move_interval = max(self.min_interval, self.move_interval - 0.008)
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def set_direction(self, dx, dy):
        # Prevent reversing into itself
        if self.direction[0] + dx == 0 and self.direction[1] + dy == 0 and len(self.snake) > 1:
            return
        self.next_direction = (dx, dy)

app = Ursina()

# Board base
board = Entity(
    model='plane',
    scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(0, -0.5, 0),
    color=color.dark_gray,
    collider='box'
)

# Grid lines / tiles for visual clarity
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        tile = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.95, 0.1, CELL_SIZE * 0.95),
            position=(x - BOARD_OFFSET, -0.2, y - BOARD_OFFSET),
            color=color.gray if (x + y) % 2 == 0 else color.light_gray,
            collider='box'
        )

# Camera looking down at an angle
camera.position = (0, 22, 14)
camera.rotation = (55, 0, 0)
camera.fov = 60

# UI
score_text = Text(
    text='Score: 0',
    position=(0.5, 0.95, 0),
    scale=2,
    origin=(0.5, 0.5),
    color=color.white,
    background=True
)
title_text = Text(
    text='SNAKE 3D',
    position=(-0.5, 0.95, 0),
    scale=2,
    origin=(0.5, 0.5),
    color=color.yellow,
    background=True
)
game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0, 0),
    scale=4,
    origin=(0.5, 0.5),
    color=color.red,
    background=True,
    enabled=False
)
help_text = Text(
    text='Arrows / WASD to move  |  R to restart',
    position=(0, -0.95, 0),
    scale=1.2,
    origin=(0.5, 0.5),
    color=color.white,
    background=True
)

game = SnakeGame()

def input(key):
    if key == 'right' or key == 'd':
        game.set_direction(1, 0)
    elif key == 'left' or key == 'a':
        game.set_direction(-1, 0)
    elif key == 'up' or key == 'w':
        game.set_direction(0, -1)
    elif key == 'down' or key == 's':
        game.set_direction(0, 1)
    elif key == 'r':
        game.reset()
        game_over_text.enabled = False

def update(dt):
    if not game.game_over:
        game.move_timer += dt
        if game.move_timer >= game.move_interval:
            game.move_timer = 0
            game.move_snake()
            if game.game_over:
                game_over_text.enabled = True
    score_text.text = f'Score: {game.score}'

app.run()
