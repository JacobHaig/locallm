"""
3D Snake — single-file game built with the Ursina engine.

    pip install ursina
    python snake3d.py

Controls:  Arrow keys / WASD  -> steer
           R                   -> restart
Goal:      Eat the red cubes, do not hit the walls or yourself.
"""

from random import choice
import math

from ursina import *


# ------------------------------------------------------------------ config -
GRID = 20            # board is GRID x GRID cells
CELL = 1.0           # world units per cell

BASE_STEP = 0.22     # seconds per move at score 0
MIN_STEP = 0.07      # fastest a move may get
SPEEDUP = 0.006      # speed gained per food eaten

START_LENGTH = 3

FLOOR = color.rgb(48, 58, 48)
LINE = color.rgb(96, 112, 96)
WALL = color.rgb(70, 100, 140)
HEAD_COLOR = color.rgb(190, 255, 90)
BODY_COLOR = color.rgb(70, 200, 90)
FOOD_COLOR = color.rgb(255, 70, 60)
DEAD_COLOR = color.rgb(140, 70, 70)

KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def cell_position(i, j):
    """Convert a grid cell (i, j) into a world position."""
    return Vec3((i - (GRID - 1) / 2) * CELL, 0.5, (j - (GRID - 1) / 2) * CELL)


# --------------------------------------------------------------------- app --
app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False

camera.position = (0, 16, -16)
camera.rotation_x = 45
camera.fov = 90


def build_board():
    """Floor, grid lines and the four walls."""
    Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL), position=(0, 0, 0), color=FLOOR)

    for k in range(GRID + 1):
        t = -GRID * CELL / 2 + k * CELL
        Entity(model='cube', scale=(0.04, 0.02, GRID * CELL), position=(t, 0.03, 0), color=LINE)
        Entity(model='cube', scale=(GRID * CELL, 0.02, 0.04), position=(0, 0.03, t), color=LINE)

    half = GRID * CELL / 2
    Entity(model='cube', scale=(GRID * CELL + 1.0, 1.0, 0.5), position=(0, 0.5, half + 0.25), color=WALL)
    Entity(model='cube', scale=(GRID * CELL + 1.0, 1.0, 0.5), position=(0, 0.5, -half - 0.25), color=WALL)
    Entity(model='cube', scale=(0.5, 1.0, GRID * CELL + 1.0), position=(half + 0.25, 0.5, 0), color=WALL)
    Entity(model='cube', scale=(0.5, 1.0, GRID * CELL + 1.0), position=(-half - 0.25, 0.5, 0), color=WALL)


build_board()

score_text = Text(text='SCORE  0', position=(-0.86, 0.44), scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD  steer        R  restart',
                 position=(-0.86, -0.45), scale=1.0, color=color.rgb(200, 200, 200))
message_text = Text(text='', position=(0, 0.12), origin=(0, 0), scale=2.4, color=color.white)


# -------------------------------------------------------------------- game --
class SnakeGame:
    def __init__(self):
        self.cells = []        # [(i, j)]  index 0 = head
        self.entities = []     # cube entities, index 0 = head
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.food = None
        self.food_cell = None
        self.score = 0
        self.step_time = BASE_STEP
        self.timer = 0.0
        self.over = False
        self.reset()

    # -- helpers ----------------------------------------------------------
    def make_segment(self, cell, col):
        return Entity(model='cube', scale=(0.92, 0.92, 0.92),
                      position=cell_position(*cell), color=col)

    def clear(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.cells = []
        if self.food:
            destroy(self.food)
            self.food = None
        self.food_cell = None

    def reset(self):
        self.clear()
        mid = GRID // 2
        for n in range(START_LENGTH):
            cell = (mid, mid - n)
            self.cells.append(cell)
            self.entities.append(self.make_segment(cell, HEAD_COLOR if n == 0 else BODY_COLOR))
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.score = 0
        self.step_time = BASE_STEP
        self.timer = 0.0
        self.over = False
        message_text.text = ''
        score_text.text = f'SCORE  {self.score}'
        self.spawn_food()

    def spawn_food(self):
        taken = set(self.cells)
        free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in taken]
        if not free:                      # board completely filled -> you win
            self.finish('YOU WIN!  press R to play again')
            return
        self.food_cell = choice(free)
        if self.food:
            destroy(self.food)
        self.food = Entity(model='cube', scale=0.6, color=FOOD_COLOR,
                           position=cell_position(*self.food_cell))

    def recolor(self):
        for n, e in enumerate(self.entities):
            e.color = HEAD_COLOR if n == 0 else BODY_COLOR

    def steer(self, new_direction):
        """Queue a new direction, refusing 180 degree turns."""
        if new_direction == (-self.direction[0], -self.direction[1]):
            return
        self.pending = new_direction

    def finish(self, text):
        self.over = True
        message_text.text = text
        for e in self.entities:
            e.color = DEAD_COLOR

    # -- main loop --------------------------------------------------------
    def step(self):
        self.direction = self.pending
        hx, hy = self.cells[0]
        dx, dy = self.direction
        new = (hx + dx, hy + dy)
        i, j = new

        eating = (new == self.food_cell)
        body = self.cells if eating else self.cells[:-1]

        if not (0 <= i < GRID and 0 <= j < GRID) or new in body:
            self.finish('GAME OVER  -  press R to restart')
            return

        # add the new head
        self.entities.insert(0, self.make_segment(new, HEAD_COLOR))
        self.cells.insert(0, new)

        if eating:
            self.score += 1
            score_text.text = f'SCORE  {self.score}'
            self.step_time = max(MIN_STEP, BASE_STEP - SPEEDUP * self.score)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.entities.pop())

        self.recolor()

    def update(self):
        # spinning, bobbing food
        if self.food:
            self.food.rotation_y += time() * 110
            self.food.y = 0.5 + math.sin(self.food.rotation_y * 0.03) * 0.1

        if self.over:
            return

        self.timer += time()
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()


def update():
    game.update()


def input(key):
    if key in KEYMAP:
        game.steer(KEYMAP[key])
    elif key == 'r':
        game.reset()


game = SnakeGame()
app.run()
