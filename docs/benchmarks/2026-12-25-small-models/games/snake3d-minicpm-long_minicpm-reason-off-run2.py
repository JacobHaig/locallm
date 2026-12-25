import random
import sys
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina()

# Grid size
GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_WIDTH = GRID_SIZE
BOARD_HEIGHT = GRID_SIZE

# Colors
BG_COLOR = color.rgb(40, 50, 70)
SNAKE_HEAD_COLOR = color.lime
SNAKE_BODY_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.darkgray
TEXT_COLOR = color.white

# Camera angle
camera_pitch = -25
camera_yaw = -90

# Directions
DIRECTIONS = {
    'up': Vec2(0, 1),
    'down': Vec2(0, -1),
    'left': Vec2(-1, 0),
    'right': Vec2(1, 0),
}

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = Vec2(1, 0)  # moving right
        self.pending_direction = None
        self.score = 0
        self.speed = 8.0
        self.game_over = False
        self.won = False
        self.spawn_food()
        self.build_board()
        self.build_snake()
        self.build_score_text()

    def spawn_food(self):
        free_cells = [
            (x, y)
            for x in range(GRID_SIZE)
            for y in range(GRID_SIZE)
            if (x, y) not in self.snake
        ]
        if not free_cells:
            self.won = True
            self.food_pos = None
            return
        self.food_pos = random.choice(free_cells)

    def build_board(self):
        # Remove existing board if any
        for entity in self.board_entities:
            destroy(entity)
        self.board_entities = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                block = Entity(
                    model='cube',
                    position=(x - GRID_SIZE / 2, -0.5, y - GRID_SIZE / 2),
                    scale=(CELL_SIZE, CELL_SIZE, 0.1),
                    color=color.rgba(60, 70, 90, 255),
                    collider='box',
                )
                self.board_entities.append(block)

    def build_snake(self):
        for i, (x, y) in enumerate(self.snake):
            color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR
            block = Entity(
                model='cube',
                position=(x - GRID_SIZE / 2, 0.5, y - GRID_SIZE / 2),
                scale=(CELL_SIZE, CELL_SIZE, 0.1),
                color=color,
                collider='box',
            )
            self.snake_entities = getattr(self, 'snake_entities', [])
            self.snake_entities.append(block)

    def build_score_text(self):
        self.score_text = Text(
            text='Score: 0',
            position=window.left + 20, window.top - 40,
            scale=2, color=TEXT_COLOR, origin=('left', 'top'),
        )

    def update_snake(self):
        if self.pending_direction:
            self.direction = self.pending_direction
            self.pending_direction = None

        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction.x, head_y + self.direction.y)

        # Wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.game_over = True
            return

        # Self collision (allow tail to move if not eating)
        if new_head in self.snake[:-1] or new_head in self.snake:
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        # Check food
        if self.food_pos == new_head:
            self.score += 1
            self.speed = min(25.0, 8.0 + self.score * 0.35)
            self.spawn_food()
            # grow: don't pop
        else:
            self.snake.pop()

        # Rebuild snake entities
        for entity in self.snake_entities:
            destroy(entity)
        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR
            block = Entity(
                model='cube',
                position=(x - GRID_SIZE / 2, 0.5, y - GRID_SIZE / 2),
                scale=(CELL_SIZE, CELL_SIZE, 0.1),
                color=color,
                collider='box',
            )
            self.snake_entities.append(block)

        # Rebuild food
        for entity in self.food_entities:
            destroy(entity)
        self.food_entities = []
        if self.food_pos:
            x, y = self.food_pos
            block = Entity(
                model='cube',
                position=(x - GRID_SIZE / 2, -0.2, y - GRID_SIZE / 2),
                scale=(CELL_SIZE, CELL_SIZE, 0.1),
                color=FOOD_COLOR,
                collider='box',
            )
            self.food_entities.append(block)

        self.score_text.text = f'Score: {self.score}'

    def input(self, key):
        if key in ('arrow_up', 'w', 'up'):
            if self.direction != Vec2(0, -1):
                self.pending_direction = Vec2(0, 1)
            else:
                self.pending_direction = None
        elif key in ('arrow_down', 's', 'down'):
            if self.direction != Vec2(0, 1):
                self.pending_direction = Vec2(0, -1)
            else:
                self.pending_direction = None
        elif key in ('arrow_left', 'a', 'left'):
            if self.direction != Vec2(1, 0):
                self.pending_direction = Vec2(-1, 0)
            else:
                self.pending_direction = None
        elif key in ('arrow_right', 'd', 'right'):
            if self.direction != Vec2(-1, 0):
                self.pending_direction = Vec2(1, 0)
            else:
                self.pending_direction = None
        elif key == 'r' or key == 'space':
            if self.game_over or self.won:
                self.reset()
        elif key == 'escape':
            app.quit()

def update():
    if game.game_over or game.won:
        return
    if len(held_keys) & (ord('w') | ord('up') | ord('s') | ord('down') | ord('a') | ord('left') | ord('d') | ord('right')):
        pass
    game.update_snake()
    if game.speed > 0:
        game.timer += 0
    # Use a simple timer via global
    if hasattr(update, 't'):
        update.t += 1 / game.speed
    else:
        update.t = 0
    if update.t > 1:
        update.t = 0

# Global timer
update.t = 0

# Create game
game = SnakeGame()

# Setup scene
window.color = BG_COLOR
camera.position = (0, 5, 20)
camera.look_at((0, 0, 0))
camera.pitch = camera_pitch
camera.yaw = camera_yaw

# Background grid
for x in range(-GRID_SIZE, GRID_SIZE + 1, 2):
    for y in range(-GRID_SIZE, GRID_SIZE + 1, 2):
        line = Entity(
            model='quad',
            position=(x, 0, y),
            scale=(0.5, 0.5),
            color=color.rgb(80, 90, 110),
            collider=None,
        )

# Ground
ground = Entity(
    model='plane',
    scale=(GRID_SIZE + 2, GRID_SIZE + 2),
    color=color.rgba(30, 40, 60, 255),
    collider='plane',
)

# UI overlay
hud = Entity(ignore_render=True)
score_text = Text(
    parent=hud,
    text='Score: 0',
    position=(-window.width / 2 + 30, window.height / 2 - 30),
    scale=2, color=TEXT_COLOR, origin=('left', 'center'),
)
game_over_text = Text(
    parent=hud,
    text='GAME OVER\nPress R to restart',
    position=(-window.width / 2 + 30, window.height / 2 - 30),
    scale=2, color=color.rgb(255, 100, 100), origin=('left', 'center'),
    visible=False,
)
win_text = Text(
    parent=hud,
    text='YOU WIN!\nPress R to restart',
    position=(-window.width / 2 + 30, window.height / 2 - 30),
    scale=2, color=color.rgb(100, 255, 100), origin=('left', 'center'),
    visible=False,
)

def update():
    global update_t
    if not hasattr(update, 't'):
        update.t = 0
    update.t += 1 / max(0.5, game.speed)
    if update.t > 1:
        update.t = 0
        if not game.game_over and not game.won:
            game.update_snake()

def input(key):
    if key in ('arrow_up', 'w', 'up'):
        if game.direction != Vec2(0, -1):
            game.pending_direction = Vec2(0, 1)
    elif key in ('arrow_down', 's', 'down'):
        if game.direction != Vec2(0, 1):
            game.pending_direction = Vec2(0, -1)
    elif key in ('arrow_left', 'a', 'left'):
        if game.direction != Vec2(1, 0):
            game.pending_direction = Vec2(-1, 0)
    elif key in ('arrow_right', 'd', 'right'):
        if game.direction != Vec2(-1, 0):
            game.pending_direction = Vec2(1, 0)
    elif key in ('r', 'space'):
        if game.game_over or game.won:
            game.reset()
            update_t = 0
    elif key == 'escape':
        app.quit()

# Initial reset to build entities
game.reset()

# Update score text on reset
def on_start():
    game.score_text.text = f'Score: {game.score}'

app.run()
