"""
3D Snake - a complete, playable snake game built with the Ursina engine.

Controls:  Arrow keys / W A S D  ->  steer
           R                     ->  restart after a game over
"""

import random
from math import atan2, degrees, sin

from ursina import *

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
GRID = 20                     # 20 x 20 board
HALF = (GRID - 1) / 2.0       # centre offset so the board sits on the origin

START_STEP = 0.20             # seconds per move at the beginning
MIN_STEP = 0.075              # fastest allowed move
STEP_PER_FOOD = 0.004         # speed up this much for every food eaten

WALL_T = 0.5                  # wall thickness
WALL_H = 1.2                  # wall height

CAM_Y = 20.0                  # camera height
CAM_Z = -15.6                 # camera distance behind the board

DIRECTIONS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}

KEYMAP = {
    'w': 'up',         'up arrow': 'up',
    's': 'down',       'down arrow': 'down',
    'a': 'left',       'left arrow': 'left',
    'd': 'right',      'right arrow': 'right',
}


def cell_x(gx):
    return gx - HALF


def cell_z(gy):
    return gy - HALF


# ----------------------------------------------------------------------------
# Camera
# ----------------------------------------------------------------------------
def setup_camera():
    cam = camera
    cam.position = (0, CAM_Y, CAM_Z)
    cam.rotation_x = degrees(atan2(CAM_Y, abs(CAM_Z)))   # looks straight at the board
    cam.rotation_y = 0
    cam.rotation_z = 0
    try:
        cam.fov = 60
    except Exception:
        pass
    return cam


def setup_light():
    try:
        sun = DirectionalLight()
        sun.rotation = (55, -35, 0)
        return sun
    except Exception:
        return None


# ----------------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------------
class SnakeGame(Entity):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.segments = []
        self.body = []
        self.food = None
        self.food_cell = (0, 0)
        self.high_score = 0
        self.alive = True
        self.r_held = False
        self._build_arena()
        self._build_ui()
        self.new_game()

    # ---------------------------------------------------------------- world
    def _build_arena(self):
        # ground slab under the board
        Entity(model='cube', position=(0, -0.6, 0), scale=(GRID + 4, 0.6, GRID + 4),
               color=color.rgb(24, 52, 38))

        # checker board
        for gx in range(GRID):
            for gy in range(GRID):
                shade = color.rgb(54, 114, 72) if (gx + gy) % 2 else color.rgb(42, 92, 58)
                Entity(model='cube', scale=(1, 0.06, 1),
                       position=(cell_x(gx), 0.03, cell_z(gy)), color=shade)

        # border walls
        walls = [
            ((0, WALL_H / 2, HALF + WALL_T / 2), (GRID + 2 * WALL_T, WALL_H, WALL_T)),
            ((0, WALL_H / 2, -(HALF + WALL_T / 2)), (GRID + 2 * WALL_T, WALL_H, WALL_T)),
            ((HALF + WALL_T / 2, WALL_H / 2, 0), (WALL_T, WALL_H, GRID)),
            ((-(HALF + WALL_T / 2), WALL_H / 2, 0), (WALL_T, WALL_H, GRID)),
        ]
        for pos, scale in walls:
            Entity(model='cube', position=pos, scale=scale,
                   color=color.rgb(198, 166, 122))

    # ------------------------------------------------------------------- ui
    def _build_ui(self):
        self.score_text = Text(text='', position=(-0.87, 0.46), origin=(0, 0),
                               scale=1.6, color=color.white)
        self.hint_text = Text(text='', position=(-0.87, -0.46), origin=(0, 0),
                              scale=1.0, color=color.rgba(235, 235, 235, 220))
        self.center_text = Text(text='', position=(0, 0.03), origin=(0.5, 0.5),
                                scale=2.4, color=color.rgb(255, 228, 110))

    def _refresh_text(self):
        self.score_text.text = 'Score: {0}    Best: {1}'.format(self.score, self.high_score)
        self.hint_text.text = 'Speed: {0:.1f} cells/sec   |   Arrows / WASD to move'.format(
            1.0 / self.step_delay)

    # ------------------------------------------------------------- new game
    def new_game(self):
        for ent in self.segments:
            destroy(ent)
        self.segments = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

        self.body = [(10, 7), (10, 6), (10, 5)]      # head first
        self.direction = 'up'
        self.pending = 'up'
        self.score = 0
        self.step_delay = START_STEP
        self.timer = 0.0
        self.alive = True
        self.center_text.text = ''

        self._spawn_food()
        self._sync_snake()
        self._refresh_text()

    # ----------------------------------------------------------------- food
    def _spawn_food(self):
        taken = set(self.body)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in taken]
        if not free:
            self._end_game('YOU WIN!  The board is full!')
            return
        self.food_cell = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                               color=color.rgb(255, 140, 40))
        self.food.position = (cell_x(self.food_cell[0]), 0.6, cell_z(self.food_cell[1]))

    # -------------------------------------------------------- snake drawing
    def _sync_snake(self):
        while len(self.segments) < len(self.body):
            self.segments.append(Entity(model='cube', color=color.green))
        while len(self.segments) > len(self.body):
            destroy(self.segments.pop())

        total = max(1, len(self.body))
        for i, (ent, cell) in enumerate(zip(self.segments, self.body)):
            ent.position = (cell_x(cell[0]), 0.5, cell_z(cell[1]))
            ent.color = color.lerp(color.lime, color.rgb(18, 130, 88),
                                   i / total if total > 1 else 0.0)
            s = 0.95 if i == 0 else 0.85
            ent.scale = (s, s, s)

    # ---------------------------------------------------------------- input
    def _steer(self):
        for key, direction in KEYMAP.items():
            if held_keys.get(key):
                self.pending = direction
                break

    def _check_restart(self):
        pressed = held_keys.get('r', 0)
        if pressed and not self.r_held:
            self.r_held = True
            self.new_game()
        elif not pressed:
            self.r_held = False

    # ----------------------------------------------------------------- step
    def _step(self):
        # ignore a direction that would reverse the snake into itself
        nx_dir, ny_dir = DIRECTIONS[self.pending]
        cx, cy = DIRECTIONS[self.direction]
        if (nx_dir, ny_dir) == (-cx, -cy):
            self.pending = self.direction

        self.direction = self.pending
        hx, hy = self.body[0]
        dx, dy = DIRECTIONS[self.direction]
        nx, ny = hx + dx, hy + dy

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self._end_game('You hit the wall!')
            return

        eating = (nx, ny) == self.food_cell
        occupied = self.body if eating else self.body[:-1]
        if (nx, ny) in occupied:
            self._end_game('You bit yourself!')
            return

        self.body.insert(0, (nx, ny))
        if eating:
            self.score += 1
            if self.score > self.high_score:
                self.high_score = self.score
            self.step_delay = max(MIN_STEP, START_STEP - self.score * STEP_PER_FOOD)
            self._spawn_food()
        else:
            self.body.pop()

        self._sync_snake()
        self._refresh_text()

    # ------------------------------------------------------------- game over
    def _end_game(self, reason):
        if not self.alive:
            return
        self.alive = False
        for ent in self.segments:
            ent.color = color.rgb(210, 60, 60)
        self.center_text.text = (
            'GAME OVER\n{0}\nScore: {1}   Best: {2}\nPress  R  to play again'
            .format(reason, self.score, self.high_score))

    # --------------------------------------------------------------- update
    def update(self):
        dt = min(time.dt, 0.1)

        if not self.alive:
            self._check_restart()
            return

        self._steer()

        if self.food is not None:
            self.food.rotation_y += dt * 140
            self.food.rotation_x += dt * 70
            self.food.y = 0.6 + sin(time.real_time_time * 3.0) * 0.12

        self.timer += dt
        moves = 0
        while self.alive and self.timer >= self.step_delay and moves < 4:
            self.timer -= self.step_delay
            self._step()
            moves += 1
        if self.timer > self.step_delay:
            self.timer = 0.0


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    app = Ursina()
    setup_camera()
    setup_light()
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
