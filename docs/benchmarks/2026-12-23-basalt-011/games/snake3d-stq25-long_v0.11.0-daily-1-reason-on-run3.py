"""
3D Snake - a complete, playable 3D snake game built with the Ursina engine.

    pip install ursina
    python snake3d.py

Controls
--------
Arrow keys / WASD : steer the snake
R                 : restart after a crash (or a win)

The snake walks step by step over a 20x20 grid.  Every apple eaten makes the
snake longer and the stepping speed faster.  Hitting a wall or your own body
ends the game.
"""

import math
import random

from ursina import *

# --------------------------------------------------------------- config ----
GRID = 20                  # 20 x 20 cells
HALF = GRID / 2.0          # board is centred on the origin

START_STEP_TIME = 0.25     # seconds per step when score == 0
MIN_STEP_TIME = 0.07       # fastest step time allowed
SPEEDUP_PER_POINT = 0.006  # seconds shaved off every point

HEAD_COLOR = color.rgb(90, 235, 140)
BODY_COLOR = color.rgb(35, 175, 100)
DEAD_COLOR = color.rgb(215, 70, 70)

# +z is "up" on screen (camera looks from -z), +x is "right"
KEY_MAP = (
    ('up arrow',    (0, 1)),
    ('w',           (0, 1)),
    ('down arrow',  (0, -1)),
    ('s',           (0, -1)),
    ('left arrow',  (-1, 0)),
    ('a',           (-1, 0)),
    ('right arrow', (1, 0)),
    ('d',           (1, 0)),
)

try:
    HELD_KEYS = held_keys          # keys currently pressed (set / dict)
except NameError:                  # fallback if not exported directly
    HELD_KEYS = window.held_keys


def cell(x, z, y=0.5):
    """World-space position of the centre of grid cell (x, z)."""
    return Vec3(x - HALF + 0.5, y, z - HALF + 0.5)


class Snake3D(Scene):
    def __init__(self):
        super().__init__()

        window.title = '3D Snake'
        window.exit_on_esc = True

        # ---- camera: looking down at the board from an angle ----
        camera.position = (0, 19, -19)
        camera.rotation = (45, 0, 0)
        camera.field_of_view = 58

        self.segments = []       # Entity per snake cell (head first)
        self.snake = []          # [(x, z), ...] head first
        self.food = None
        self.food_cell = None
        self.prev_keys = set()

        self.build_board()
        self.build_ui()
        self.reset()

    # ---------------------------------------------------------- board -----
    def build_board(self):
        Entity(model='cube', scale=(GRID, 0.4, GRID), position=(0, -0.2, 0),
               color=color.rgb(38, 46, 60))

        grid_color = color.rgb(72, 84, 104)
        for i in range(GRID + 1):
            p = i - HALF
            Entity(model='cube', scale=(0.06, 0.02, GRID), position=(p, 0.01, 0),
                   color=grid_color)
            Entity(model='cube', scale=(GRID, 0.02, 0.06), position=(0, 0.01, p),
                   color=grid_color)

        wall = color.rgb(135, 72, 84)
        Entity(model='cube', scale=(GRID + 1.2, 1.4, 0.6),
               position=(0, 0.7, -HALF - 0.3), color=wall)
        Entity(model='cube', scale=(GRID + 1.2, 1.4, 0.6),
               position=(0, 0.7, HALF + 0.3), color=wall)
        Entity(model='cube', scale=(0.6, 1.4, GRID + 1.2),
               position=(-HALF - 0.3, 0.7, 0), color=wall)
        Entity(model='cube', scale=(0.6, 1.4, GRID + 1.2),
               position=(HALF + 0.3, 0.7, 0), color=wall)

    def build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.87, 0.44),
                               scale=1.7, color=color.white)
        Text(text='Arrows / WASD to steer    -    R to restart',
             position=(0, -0.45), scale=1.1, color=color.gray)
        self.big_text = Text(text='GAME  OVER', position=(0, 0.07),
                             scale=3.5, color=color.orange, enabled=False)
        self.small_text = Text(text='press  R  to play again', position=(0, -0.06),
                               scale=1.7, color=color.white, enabled=False)

    # --------------------------------------------------------- game setup --
    def reset(self):
        for entity in self.segments:
            destroy(entity)
        self.segments = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

        mid = GRID // 2
        self.snake = [(mid, mid + 1), (mid, mid), (mid, mid - 1)]  # head first
        self.direction = (0, 1)
        self.next_direction = self.direction
        self.score = 0
        self.timer = 0.0
        self.clock = 0.0
        self.step_time = START_STEP_TIME
        self.alive = True
        self.prev_keys = set()

        self.food = Entity(model='cube', scale=0.8, color=color.rgb(235, 75, 75))
        self.spawn_food()

        self.score_text.text = 'Score: 0'
        self.big_text.text = 'GAME  OVER'
        self.big_text.enabled = False
        self.small_text.enabled = False
        self.refresh_segments()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:                       # board completely filled -> win
            self.end_game('YOU  WIN !')
            return
        self.food_cell = random.choice(free)
        self.food.position = cell(*self.food_cell)

    # ----------------------------------------------------------- segments --
    def refresh_segments(self):
        while len(self.segments) < len(self.snake):
            self.segments.append(Entity(model='cube', scale=0.9, color=BODY_COLOR))
        for i, seg in enumerate(self.segments):
            seg.position = cell(*self.snake[i])
            seg.rotation = (0, 0, 0)
            seg.color = HEAD_COLOR if i == 0 else BODY_COLOR

    # ------------------------------------------------------------- input ---
    def poll_input(self):
        """Only freshly pressed keys steer, so holding a key never blocks another."""
        pressed_now = {key for key, _ in KEY_MAP if key in HELD_KEYS}
        fresh = pressed_now - self.prev_keys
        self.prev_keys = pressed_now
        if fresh:
            for key, direction in KEY_MAP:
                if key in fresh:
                    self.next_direction = direction
                    break

    # ------------------------------------------------------------- stepping -
    def step(self):
        dx, dz = self.next_direction
        # ignore an instant 180 degree reversal
        if (dx, dz) != (-self.direction[0], -self.direction[1]):
            self.direction = (dx, dz)

        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        eats = (nx, nz) == self.food_cell
        # the tail cell is vacated this step unless the snake grows
        body = self.snake if eats else self.snake[:-1]

        out_of_board = not (0 <= nx < GRID and 0 <= nz < GRID)
        if out_of_board or (nx, nz) in body:
            self.end_game('GAME  OVER')
            return

        self.snake.insert(0, (nx, nz))
        if eats:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.step_time = max(MIN_STEP_TIME,
                                 START_STEP_TIME - SPEEDUP_PER_POINT * self.score)
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segments.pop())

        self.refresh_segments()

    def end_game(self, message):
        self.alive = False
        for seg in self.segments:
            seg.color = DEAD_COLOR
        self.big_text.text = message
        self.big_text.enabled = True
        self.small_text.enabled = True

    # ------------------------------------------------------------- update --
    def update(self):
        dt = time.dt()
        self.clock += dt

        # animate the apple
        if self.food is not None:
            self.food.rotation_x = 30
            self.food.rotation_y += dt * 140
            s = 0.8 + 0.10 * math.sin(self.clock * 5.0)
            self.food.scale = (s, s, s)
            self.food.position.y = 0.5 + 0.12 * math.sin(self.clock * 3.0)

        if not self.alive:
            if 'r' in HELD_KEYS:
                self.reset()
            return

        self.poll_input()

        self.timer += dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()


if __name__ == '__main__':
    app = Ursina()
    Snake3D()
    app.run()
