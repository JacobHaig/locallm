"""
3D Snake - a complete, playable Snake game built with the Ursina engine.

    pip install ursina
    python snake3d.py

Controls:  Arrow keys / WASD to steer,  R to restart,  ESC to quit.
"""

import math
import random

from ursina import *          # noqa: F401  (Entity, Text, Ursina, camera, color, ...)
import time                   # ursina keeps this module updated with .dt / .realtime


# ----------------------------------------------------------------- settings
GRID = 20                      # 20 x 20 cells
HALF = GRID / 2.0

START_STEP = 0.20              # seconds per move when score == 0
MIN_STEP = 0.07                # fastest allowed move
STEP_DECREASE = 0.008          # speed-up per food eaten

DIRS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

CAM_POS = Vec3(0, 17, -13)     # camera looks down at an angle
CAM_ROT_X = 52
HUD_DIST = 8.0                 # HUD floats this far in front of the camera


def cell_position(cell, y=0.5):
    """Grid cell (x, z) -> world position (board is centred on the origin)."""
    return Vec3(cell[0] - HALF + 0.5, y, cell[1] - HALF + 0.5)


def camera_basis():
    """Forward / up / right unit vectors of the fixed camera."""
    rx = math.radians(CAM_ROT_X)
    return (Vec3(0, -math.sin(rx), math.cos(rx)),
            Vec3(0, math.cos(rx), math.sin(rx)),
            Vec3(1, 0, 0))


# --------------------------------------------------------------- the board
def build_board():
    Entity(model='cube', scale=(GRID, 0.4, GRID),
           position=(0, -0.2, 0), color=color.rgb(46, 64, 48))

    line = color.rgb(92, 122, 98)
    for i in range(GRID + 1):
        Entity(model='cube', scale=(0.04, 0.02, GRID),
               position=(i - HALF, 0.01, 0), color=line)
        Entity(model='cube', scale=(GRID, 0.02, 0.04),
               position=(0, 0.01, i - HALF), color=line)

    wall_h, t = 1.0, 0.5
    wall = color.rgb(118, 84, 60)
    Entity(model='cube', scale=(GRID + 2 * t, wall_h, t),
           position=(0, wall_h / 2 - 0.4, -HALF - t / 2), color=wall)
    Entity(model='cube', scale=(GRID + 2 * t, wall_h, t),
           position=(0, wall_h / 2 - 0.4, HALF + t / 2), color=wall)
    Entity(model='cube', scale=(t, wall_h, GRID + 2 * t),
           position=(-HALF - t / 2, wall_h / 2 - 0.4, 0), color=wall)
    Entity(model='cube', scale=(t, wall_h, GRID + 2 * t),
           position=(HALF + t / 2, wall_h / 2 - 0.4, 0), color=wall)


# ------------------------------------------------------------------ game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.snake_entities = []
        self.snake_cells = []          # head first
        self.food = None
        self.food_cell = None
        self.direction = 'right'
        self.pending = []
        self.score = 0
        self.dead = False
        self.won = False
        self.step_time = START_STEP
        self.timer = START_STEP
        self.build_ui()
        self.reset()

    # ---------------------------------------------------------------- ui
    def build_ui(self):
        fwd, up, _right = camera_basis()
        base = CAM_POS + fwd * HUD_DIST
        rot = (CAM_ROT_X, 0, 0)
        self.score_text = Text(text='', font='Vera', scale=0.85, color=color.white,
                               position=base + up * 3.4, rotation=rot)
        self.hint_text = Text(text='ARROWS / WASD  steer      R  restart      ESC  quit',
                              font='Vera', scale=0.7, color=color.gray,
                              position=base - up * 3.7, rotation=rot)
        self.message_text = Text(text='', font='Vera', scale=1.0, color=color.orange,
                                 position=base, rotation=rot)

    def update_ui(self):
        speed = START_STEP / self.step_time
        self.score_text.text = 'SCORE {}    LEN {}    SPEED {:.2f}x'.format(
            self.score, len(self.snake_cells), speed)

    # -------------------------------------------------------------- reset
    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        self.snake_cells = []
        if self.food is not None:
            destroy(self.food)
            self.food = None
        self.food_cell = None

        for i, cell in enumerate([(10, 10), (9, 10), (8, 10)]):
            e = Entity(model='cube', scale=0.9, position=cell_position(cell),
                       color=color.lime if i == 0 else color.green)
            self.snake_entities.append(e)
            self.snake_cells.append(cell)

        self.direction = 'right'
        self.pending = []
        self.score = 0
        self.step_time = START_STEP
        self.timer = START_STEP
        self.dead = False
        self.won = False
        self.message_text.text = ''
        self.spawn_food()
        self.update_ui()

    # --------------------------------------------------------------- food
    def spawn_food(self):
        taken = set(self.snake_cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in taken]
        if not free:                      # board completely filled
            self.finish('YOU WIN!', color.gold)
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.7,
                           position=cell_position(self.food_cell, 0.55),
                           color=color.rgb(220, 60, 60))

    # -------------------------------------------------------------- input
    def try_turn(self, direction):
        if self.dead or self.won:
            return
        last = self.pending[-1] if self.pending else self.direction
        if direction == last or direction == OPPOSITE[last]:
            return
        if len(self.pending) < 2:
            self.pending.append(direction)

    # ------------------------------------------------------------- update
    def update(self):
        if self.food is not None:
            self.food.rotation_y += time.dt * 110
            self.food.y = 0.55 + math.sin(time.realtime * 4.0) * 0.12

        if self.dead or self.won:
            return

        self.timer -= time.dt
        if self.timer <= 0:
            self.timer = self.step_time
            self.move()

    # --------------------------------------------------------------- move
    def move(self):
        if self.pending:
            self.direction = self.pending.pop(0)

        dx, dz = DIRS[self.direction]
        hx, hz = self.snake_cells[0]
        new = (hx + dx, hz + dz)

        # wall
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            return self.finish('GAME OVER - PRESS R TO RESTART', color.red)

        eating = (new == self.food_cell)
        # the tail cell is vacated this tick unless we are growing
        body = self.snake_cells if eating else self.snake_cells[:-1]
        if new in body:
            return self.finish('GAME OVER - PRESS R TO RESTART', color.red)

        shade = 0.45 if len(self.snake_cells) % 2 else 0.60
        seg = Entity(model='cube', scale=0.9, position=cell_position(new),
                     color=color.rgb(int(40 * shade), int(210 * shade), int(70 * shade)))
        self.snake_entities.insert(0, seg)
        self.snake_cells.insert(0, new)

        if eating:
            self.score += 1
            self.step_time = max(MIN_STEP, START_STEP - self.score * STEP_DECREASE)
            self.spawn_food()
        else:
            destroy(self.snake_entities.pop())
            self.snake_cells.pop()

        self.update_ui()

    # ------------------------------------------------------------- finish
    def finish(self, message, message_color):
        if message.startswith('YOU WIN'):
            self.won = True
        else:
            self.dead = True
            if self.snake_entities:
                self.snake_entities[0].color = color.red
        self.message_text.text = message
        self.message_text.color = message_color


# --------------------------------------------------------------- key input
game = None


def input(key):
    if game is None:
        return
    k = str(key).lower()
    if k in ('up arrow', 'w'):
        game.try_turn('up')
    elif k in ('down arrow', 's'):
        game.try_turn('down')
    elif k in ('left arrow', 'a'):
        game.try_turn('left')
    elif k in ('right arrow', 'd'):
        game.try_turn('right')
    elif k == 'r':
        game.reset()
    elif k == 'escape':
        application.quit()


# -------------------------------------------------------------------- main
def main():
    global game
    Ursina()
    window.title = '3D Snake'
    window.color = color.rgb(16, 20, 28)
    window.exit_button.visible = False

    camera.position = CAM_POS
    camera.rotation = (CAM_ROT_X, 0, 0)
    camera.fov = 60

    DirectionalLight(rotation=(50, -30, 0), color=color.color(0, 0, 0.9),
                     orthographic_size=30, shadow_intensity=0.5)

    build_board()
    game = SnakeGame()

    app.run()


if __name__ == '__main__':
    main()
