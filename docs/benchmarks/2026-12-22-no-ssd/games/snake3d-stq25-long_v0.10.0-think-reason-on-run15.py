"""
3D Snake - a playable snake game on a 20x20 grid, rendered in 3D with Ursina.

Install:  pip install ursina
Run:      python snake3d.py

Controls:
    Arrow keys / WASD  -> steer the snake
    R                  -> restart
    ESC                -> quit
"""

from ursina import *
import random
import math
import sys

# ------------------------------------------------------------------ settings
GRID = 20                    # 20 x 20 board
CELL = 1.0                   # world units per cell
HALF = (GRID - 1) / 2.0      # keeps the board centred on the origin

SEG_SCALE = 0.9              # size of one snake segment
SEG_Y = SEG_SCALE / 2.0
FOOD_SCALE = 0.65
FOOD_Y = 0.42

START_INTERVAL = 0.22        # seconds per step at the beginning
MIN_INTERVAL = 0.07          # fastest possible step
SPEED_STEP = 0.008           # speed-up per eaten apple

START_LENGTH = 3

BOARD_COLOR = color.rgb(38, 62, 38)
LINE_COLOR = color.rgb(70, 100, 70)
WALL_COLOR = color.rgb(120, 128, 138)
BODY_COLOR = color.rgb(60, 190, 90)
HEAD_COLOR = color.rgb(150, 255, 150)
FOOD_COLOR = color.rgb(235, 70, 70)

KEYMAP = {
    'up arrow':    (0, 1),  'w': (0, 1),
    'down arrow':  (0, -1), 's': (0, -1),
    'left arrow':  (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0),  'd': (1, 0),
}


def cell_pos(cx, cy, y=SEG_Y):
    """Convert grid coordinates to a world position."""
    return Vec3((cx - HALF) * CELL, y, (cy - HALF) * CELL)


# ------------------------------------------------------------------- game
class SnakeGame:

    def __init__(self):
        self.segments = []
        self.build_scene()
        self.build_ui()
        self.reset()

    # ------------------------------------------------------------- building
    def build_scene(self):
        size = GRID * CELL

        # ground
        Plane(scale=(size + 4, size + 4), y=0, color=BOARD_COLOR)

        # grid lines
        for i in range(GRID + 1):
            p = (i - GRID / 2.0) * CELL
            Cube(position=(p, 0.01, 0), scale=(0.04, 0.02, size), color=LINE_COLOR)
            Cube(position=(0, 0.01, p), scale=(size, 0.02, 0.04), color=LINE_COLOR)

        # walls
        w, h = 0.4, 1.1
        edge = size / 2.0
        Cube(position=(-edge - w / 2, h / 2, 0), scale=(w, h, size + 2 * w), color=WALL_COLOR)
        Cube(position=(edge + w / 2, h / 2, 0), scale=(w, h, size + 2 * w), color=WALL_COLOR)
        Cube(position=(0, h / 2, -edge - w / 2), scale=(size + 2 * w, h, w), color=WALL_COLOR)
        Cube(position=(0, h / 2, edge + w / 2), scale=(size + 2 * w, h, w), color=WALL_COLOR)

        # a bit of light so the cubes are not flat
        try:
            DirectionalLight(rotation=(50, -30, 0), intensity=0.6)
        except Exception:
            pass

        # apple
        self.food = Cube(scale=FOOD_SCALE, color=FOOD_COLOR)

    def build_ui(self):
        self.score_text = Text(text='', position=(-0.86, 0.44), scale=1.6,
                               color=color.white, parent=camera.ui)
        self.speed_text = Text(text='', position=(-0.86, 0.37), scale=1.1,
                               color=color.gray, parent=camera.ui)
        self.help_text = Text(text='ARROWS / WASD: steer     R: restart     ESC: quit',
                              position=(-0.86, -0.46), scale=1.0,
                              color=color.gray, parent=camera.ui)
        self.big_text = Text(text='', position=(0, 0.06), origin=(0, 0), scale=4,
                             color=color.red, parent=camera.ui)
        self.small_text = Text(text='', position=(0, -0.10), origin=(0, 0), scale=1.5,
                               color=color.white, parent=camera.ui)

    # --------------------------------------------------------------- state
    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments = []

        start = GRID // 2
        self.snake = [(start - i, start) for i in range(START_LENGTH)]  # head first
        self.direction = (1, 0)
        self.pending = None
        self.score = 0
        self.interval = START_INTERVAL
        self.timer = 0.0
        self.game_over = False

        self.spawn_food()
        self.sync_segments()
        self.refresh_text()
        self.big_text.text = ''
        self.small_text.text = ''

    def sync_segments(self):
        """Create / destroy cubes so that they match the snake list."""
        while len(self.segments) < len(self.snake):
            i = len(self.segments)
            seg = Cube(scale=(SEG_SCALE,) * 3,
                       color=HEAD_COLOR if i == 0 else BODY_COLOR)
            self.segments.append(seg)
        while len(self.segments) > len(self.snake):
            destroy(self.segments.pop())

        for seg, cell in zip(self.segments, self.snake):
            seg.position = cell_pos(cell[0], cell[1])

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.end_game('YOU WIN!', 'The whole board is filled - press R to play again')
            return False
        cell = random.choice(free)
        self.food_cell = cell
        self.food.position = cell_pos(cell[0], cell[1], FOOD_Y)
        return True

    def turn(self, direction):
        if self.game_over:
            return
        last = self.pending if self.pending is not None else self.direction
        if direction == last:
            return
        if direction == (-last[0], -last[1]):   # no 180 degree turns
            return
        self.pending = direction

    # ---------------------------------------------------------------- loop
    def update(self):
        # animate the apple
        self.food.rotation_y += 120 * time.dt
        self.food.y = FOOD_Y + math.sin(time.realTime * 3.0) * 0.12

        if self.game_over:
            return

        self.timer += time.dt
        while self.timer >= self.interval:
            self.timer -= self.interval
            self.step()
            if self.game_over:
                break

    def step(self):
        # apply queued direction change
        if self.pending is not None:
            self.direction = self.pending
            self.pending = None

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game('GAME OVER', 'You crashed into a wall - press R to restart')
            return

        growing = (new_head == self.food_cell)
        body = self.snake if growing else self.snake[:-1]

        # self collision
        if new_head in body:
            self.end_game('GAME OVER', 'You bit yourself - press R to restart')
            return

        self.snake.insert(0, new_head)

        if growing:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEED_STEP)
            if not self.spawn_food():
                self.sync_segments()
                return
        else:
            self.snake.pop()

        self.sync_segments()
        self.refresh_text()

    def end_game(self, title, subtitle):
        self.game_over = True
        self.big_text.text = title
        self.small_text.text = subtitle
        self.food.color = color.gray
        for seg in self.segments:
            seg.color = color.red

    def refresh_text(self):
        self.score_text.text = 'SCORE: {}'.format(self.score)
        self.speed_text.text = 'SPEED: {:.2f}x'.format(START_INTERVAL / self.interval)


# ------------------------------------------------------------------- setup
app = Ursina()
window.title = '3D Snake'
window.size = (1280, 800)
window.exit_button.visible = False
window.fps_counter.enabled = False

# camera above and behind the board, tilted down towards it
camera = Camera(position=(0, 21, -21), fov=60)
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation = (45, 0, 0)

game = SnakeGame()


def input(key):
    if key in KEYMAP:
        game.turn(KEYMAP[key])
    elif key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


def update():
    game.update()


if __name__ == '__main__':
    app.run()
