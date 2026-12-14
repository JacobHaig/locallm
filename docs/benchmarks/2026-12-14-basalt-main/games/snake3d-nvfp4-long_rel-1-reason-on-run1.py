"""
3D Snake - a single-file game written with the Ursina engine.

    pip install ursina
    python snake3d.py

Controls:  Arrow keys / WASD  ->  steer
           R                  ->  restart
           ESC                ->  quit
"""

from ursina import *
import random
import math

# ------------------------------------------------------------------ settings
GRID_SIZE   = 20          # board is GRID_SIZE x GRID_SIZE cells
CELL_SIZE   = 1.0
START_LEN   = 4
BASE_SPEED  = 4.0         # cells per second
SPEED_GAIN  = 0.30        # extra speed for every apple eaten
MAX_SPEED   = 13.0
MAX_SUBSTEP = 4           # max steps processed inside one frame

COL_HEAD   = Color(0.35, 1.00, 0.45)
COL_BODY_A = Color(0.10, 0.62, 0.28)
COL_BODY_B = Color(0.16, 0.80, 0.36)
COL_DEAD   = Color(0.85, 0.18, 0.18)
COL_FOOD   = Color(1.00, 0.28, 0.25)
COL_FLOOR  = rgb(0.16, 0.18, 0.23)
COL_LINE   = rgb(0.26, 0.29, 0.36)
COL_WALL   = rgb(0.42, 0.44, 0.52)


def cell_to_world(cx, cz):
    """Grid cell -> world position (the board is centred on the origin)."""
    return Vec3((cx - (GRID_SIZE - 1) / 2) * CELL_SIZE,
                CELL_SIZE * 0.5,
                (cz - (GRID_SIZE - 1) / 2) * CELL_SIZE)


# ------------------------------------------------------------------- window
app = Ursina(title='3D Snake', size=(1280, 720))
window.color = rgb(0.04, 0.05, 0.07)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ------------------------------------------------------------------- camera
camera.position = (0, 20, -20)
camera.fov = 70
look_at_target = Entity(position=(0, 0, 0), visible=False)
camera.look_at(look_at_target)


# --------------------------------------------------------------- directions
def flatten_direction(vec):
    """Project a world direction onto the ground and snap it to a grid axis."""
    v = Vec3(vec.x, 0, vec.z)
    if v.length() < 1e-6:
        return (0, 1)
    v = v.normalized()
    if abs(v.x) >= abs(v.z):
        return (1, 0) if v.x > 0 else (-1, 0)
    return (0, 1) if v.z > 0 else (0, -1)


DIR_UP    = flatten_direction(camera.forward)   # away from the camera
DIR_DOWN  = (-DIR_UP[0], -DIR_UP[1])
DIR_RIGHT = flatten_direction(camera.right)     # to the right on screen
DIR_LEFT  = (-DIR_RIGHT[0], -DIR_RIGHT[1])


# ------------------------------------------------------------------- board
def build_board():
    Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE), color=COL_FLOOR)
    for i in range(GRID_SIZE + 1):
        p = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='cube', scale=(0.035, 0.02, GRID_SIZE),
               position=(p, 0.02, 0), color=COL_LINE)
        Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.035),
               position=(0, 0.02, p), color=COL_LINE)

    t   = 0.6
    off = GRID_SIZE / 2 + t / 2
    Entity(model='cube', scale=(GRID_SIZE + 2 * t, 1.0, t), position=(0, 0.5, -off), color=COL_WALL)
    Entity(model='cube', scale=(GRID_SIZE + 2 * t, 1.0, t), position=(0, 0.5, off),  color=COL_WALL)
    Entity(model='cube', scale=(t, 1.0, GRID_SIZE), position=(-off, 0.5, 0), color=COL_WALL)
    Entity(model='cube', scale=(t, 1.0, GRID_SIZE), position=(off, 0.5, 0),  color=COL_WALL)


build_board()

# ---------------------------------------------------------------------- hud
title_text  = Text('3 D   S N A K E', position=(0, 0.46), scale=1.8,
                   origin=(0, 0), parent=camera.ui, color=color.white)
score_text  = Text('SCORE  0',  position=(-0.88, 0.44), scale=1.5, parent=camera.ui)
length_text = Text('LENGTH  0', position=(-0.88, 0.39), scale=1.1, color=color.light_gray, parent=camera.ui)
speed_text  = Text('SPEED  4.0', position=(0.88, 0.44), scale=1.2, anchor_x='right', parent=camera.ui)
hint_text   = Text('Arrows / WASD  steer     R  restart     ESC  quit',
                   position=(-0.88, -0.46), scale=1.0, color=color.gray, parent=camera.ui)
game_over_text = Text('', position=(0, 0.05), scale=2.0, origin=(0, 0),
                      parent=camera.ui, background=True, enabled=False)


def update_hud(score, length, speed):
    score_text.text  = 'SCORE  {}'.format(score)
    length_text.text = 'LENGTH  {}'.format(length)
    speed_text.text  = 'SPEED  {:.1f}'.format(speed)


# --------------------------------------------------------------------- game
class SnakeGame:
    def __init__(self):
        self.segments = []
        self.cells = []
        self.direction = (1, 0)
        self.queue = []
        self.food = None
        self.food_cell = None
        self.score = 0
        self.speed = BASE_SPEED
        self.timer = 0.0
        self.game_over = False
        self.reset()

    # ---------------------------------------------------------------- setup
    def clear(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        self.cells = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

    def reset(self):
        self.clear()
        self.direction = (1, 0)
        self.queue = []
        self.score = 0
        self.speed = BASE_SPEED
        self.timer = 0.0
        self.game_over = False
        game_over_text.enabled = False

        start_row = GRID_SIZE // 2
        head_x = GRID_SIZE // 2 + 1
        start = [(head_x - i, start_row) for i in range(START_LEN)]
        for cell in start:
            self.cells.append(cell)
            self.segments.append(Entity(model='cube', scale=0.9, color=COL_BODY_A))

        self.refresh()
        self.spawn_food()
        update_hud(self.score, len(self.cells), self.speed)

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.finish('YOU WIN!', 'The board is completely full.')
            return
        self.food_cell = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=0.7, color=COL_FOOD)
        self.food.position = cell_to_world(*self.food_cell)
        self.food.rotation_y = 0

    # ------------------------------------------------------------- controls
    def set_direction(self, new_dir):
        if self.game_over:
            return
        last = self.queue[-1] if self.queue else self.direction
        if new_dir == last:
            return
        if new_dir == (-last[0], -last[1]):
            return                      # no 180 degree turns
        if len(self.queue) < 2:
            self.queue.append(new_dir)

    # ---------------------------------------------------------------- logic
    def refresh(self):
        for i, (seg, cell) in enumerate(zip(self.segments, self.cells)):
            seg.position = cell_to_world(*cell)
            if self.game_over:
                seg.color = COL_DEAD
            elif i == 0:
                seg.color = COL_HEAD
            else:
                seg.color = COL_BODY_B if i % 2 else COL_BODY_A
            s = 0.95 if i == 0 else 0.9
            seg.scale = (s, s, s)

    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)

        hx, hz = self.cells[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
            self.finish('GAME OVER', 'You crashed into a wall.')
            return

        growing = (self.food_cell is not None and (nx, nz) == self.food_cell)
        body = self.cells if growing else self.cells[:-1]
        if (nx, nz) in body:
            self.finish('GAME OVER', 'You ran into yourself.')
            return

        self.cells.insert(0, (nx, nz))

        if growing:
            new_seg = Entity(model='cube', scale=0.9, color=COL_BODY_A)
            new_seg.position = cell_to_world(*self.cells[-1])
            self.segments.insert(0, new_seg)
            self.score += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_GAIN)
            self.spawn_food()
            update_hud(self.score, len(self.cells), self.speed)
        else:
            destroy(self.segments.pop())

        self.refresh()

    def finish(self, headline, reason):
        self.game_over = True
        self.refresh()
        game_over_text.text = '{}\n{}\n\nScore: {}      Length: {}      Speed: {:.1f}\n\nPress  R  to play again'.format(
            headline, reason, self.score, len(self.cells), self.speed)
        game_over_text.enabled = True

    # --------------------------------------------------------------- update
    def update_game(self):
        if self.food is not None:
            self.food.rotation_y += time.dt * 120
            self.food.y = CELL_SIZE * 0.5 + math.sin(time.time() * 4.0) * 0.12

        if self.game_over:
            return

        self.timer += min(time.dt, 0.1)
        interval = 1.0 / self.speed
        steps = 0
        while self.timer >= interval and steps < MAX_SUBSTEP and not self.game_over:
            self.timer -= interval
            steps += 1
            self.step()
        if self.timer > interval * MAX_SUBSTEP:
            self.timer = 0.0


# -------------------------------------------------------------- ursina hooks
def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(DIR_UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DIR_DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(DIR_LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(DIR_RIGHT)
    elif key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


def update():
    game.update_game()


game = SnakeGame()
app.run()
