"""
3D Snake - a complete, playable 3D snake game for the Ursina engine.

    pip install ursina
    python snake3d.py

Controls:  Arrow keys / WASD to steer,  R to restart.
"""

from ursina import *
import math
import random
from collections import deque

# ---------------------------------------------------------------- config
GRID = 20                      # 20 x 20 board
CELL = 1.0                     # size of one cell in world units
BOARD = GRID * CELL
HALF = BOARD / 2

BASE_STEP_TIME = 0.22          # seconds per move at the beginning
MIN_STEP_TIME = 0.07           # fastest allowed move time
SPEED_UP = 0.005               # seconds removed from step time per food eaten

KEY_DIRECTIONS = {
    'up arrow':    (0, 1),
    'w':           (0, 1),
    'down arrow':  (0, -1),
    's':           (0, -1),
    'left arrow':  (-1, 0),
    'a':           (-1, 0),
    'right arrow': (1, 0),
    'd':           (1, 0),
}

C_GROUND = color.rgb(30, 66, 46)
C_GRID = color.rgb(54, 112, 80)
C_WALL = color.rgb(74, 80, 108)
C_HEAD = color.rgb(102, 236, 146)
C_BODY = color.rgb(34, 170, 90)
C_DEAD = color.rgb(214, 72, 72)
C_FOOD = color.rgb(240, 78, 78)

SEG_SCALE = (CELL * 0.85, CELL * 0.80, CELL * 0.85)
SEG_Y = CELL * 0.40
HEAD_Y = CELL * 0.50


def cell_position(cell, y):
    """Grid cell (int, int) -> world position tuple."""
    return ((cell[0] + 0.5) * CELL - HALF, y, (cell[1] + 0.5) * CELL - HALF)


def yaw_of(direction):
    """Direction vector -> y rotation in degrees (model 'forward' is +z)."""
    return math.degrees(math.atan2(direction[0], direction[1]))


# ---------------------------------------------------------------- engine
app = Ursina()
Window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False
scene.background_color = color.rgb(14, 16, 26)

camera.position = (0, 26, -26)
camera.rotation = (45, 0, 0)
camera.fov = 50

# ---- board -------------------------------------------------------------
Entity(model='cube', scale=(BOARD + 2, 1, BOARD + 2), position=(0, -0.5, 0),
       color=C_GROUND)

for i in range(GRID + 1):
    p = i * CELL - HALF
    Entity(model='cube', position=(p, 0.012, 0), scale=(0.05, 0.024, BOARD), color=C_GRID)
    Entity(model='cube', position=(0, 0.012, p), scale=(BOARD, 0.024, 0.05), color=C_GRID)

WALL_H = 0.9
WALL_T = 0.4
for px, pz, sx, sz in (
        (0,            HALF + WALL_T / 2, BOARD + 2 * WALL_T, WALL_T),
        (0,           -HALF - WALL_T / 2, BOARD + 2 * WALL_T, WALL_T),
        (HALF + WALL_T / 2, 0, WALL_T, BOARD),
        (-HALF - WALL_T / 2, 0, WALL_T, BOARD)):
    Entity(model='cube', position=(px, WALL_H / 2, pz), scale=(sx, WALL_H, sz), color=C_WALL)

# ---- snake head (with eyes) --------------------------------------------
head = Entity(model='cube', scale=(CELL, CELL, CELL), position=(0, HEAD_Y, 0), color=C_HEAD)
for side in (-1, 1):
    Entity(parent=head, model='sphere', scale=0.24,
           position=(side * 0.26, 0.22, 0.40), color=color.white)
    Entity(parent=head, model='sphere', scale=0.13,
           position=(side * 0.26, 0.22, 0.48), color=color.black)

# ---- food --------------------------------------------------------------
food = Entity(model='cube', scale=0.55, color=C_FOOD)

# ---- on screen display --------------------------------------------------
hud = Text(text='', position=(-0.88, 0.44), scale=1.4, origin=(0, 0.5), color=color.white)
message = Text(text='', position=(0, 0.06), scale=2.4, origin=(0.5, 0.5), color=color.white)
hint = Text(text='WASD / ARROW KEYS  -  steer          R  -  restart',
            position=(0, -0.46), scale=1, origin=(0.5, 0),
            color=color.rgba(255, 255, 255, 150))

# ---------------------------------------------------------------- state
snake_cells = []          # list of (x, z), head first
segments = []             # one cube entity per cell, same order as snake_cells
pending = deque()         # buffered turns
direction = (1, 0)
score = 0
food_cell = None
game_over = False
did_win = False
step_timer = 0.0
food_spin = 0.0
food_phase = 0.0


# ---------------------------------------------------------------- logic
def step_interval():
    return max(MIN_STEP_TIME, BASE_STEP_TIME - score * SPEED_UP)


def level():
    return 1 + score // 5


def update_hud():
    hud.text = 'SCORE  %d        LEVEL  %d' % (score, level())


def make_segment(cell):
    return Entity(model='cube', scale=SEG_SCALE, color=C_BODY,
                  position=cell_position(cell, SEG_Y))


def update_head_visual():
    head.position = cell_position(snake_cells[0], HEAD_Y)
    head.rotation = (0, yaw_of(direction), 0)


def spawn_food():
    global food_cell
    taken = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
    if not free:
        food_cell = None
        food.enabled = False
        end_game(True)
        return
    food_cell = random.choice(free)
    food.enabled = True
    food.position = cell_position(food_cell, HEAD_Y)


def queue_turn(new_direction):
    last = pending[-1] if pending else direction
    if new_direction == last:
        return
    if new_direction[0] == -last[0] and new_direction[1] == -last[1]:
        return                      # no instant 180 degree turn
    if len(pending) < 2:
        pending.append(new_direction)


def end_game(won):
    global game_over, did_win
    game_over = True
    did_win = won
    head.color = C_DEAD
    for e in segments:
        e.color = C_DEAD
    message.text = 'YOU WIN!' if won else 'GAME OVER'
    message.text += '\nPress  R  to play again'


def step():
    global direction, score

    if pending:
        direction = pending.popleft()

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game(False)
        return

    eating = ((nx, nz) == food_cell)
    # the tail cell is vacated this move unless we grow
    body = set(snake_cells) if eating else set(snake_cells[:-1])
    if (nx, nz) in body:
        end_game(False)
        return

    old_tail = snake_cells[-1]
    snake_cells.insert(0, (nx, nz))

    # recycle the tail cube as the new head cube
    mover = segments.pop()
    mover.position = cell_position((nx, nz), SEG_Y)
    segments.insert(0, mover)

    if eating:
        score += 1
        segments.append(make_segment(old_tail))   # keep the tail -> grow
        update_hud()
        spawn_food()

    update_head_visual()


def reset_game():
    global snake_cells, segments, direction, score, game_over, did_win, step_timer
    for e in segments:
        e.destroy()
    segments = []
    snake_cells = [(6, 10), (5, 10), (4, 10)]
    direction = (1, 0)
    pending.clear()
    score = 0
    game_over = False
    did_win = False
    step_timer = 0.0
    message.text = ''
    head.color = C_HEAD
    for cell in snake_cells:
        segments.append(make_segment(cell))
    update_head_visual()
    spawn_food()
    update_hud()


# ---------------------------------------------------------------- input
def input(key):
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    d = KEY_DIRECTIONS.get(key)
    if d is not None:
        queue_turn(d)


def update():
    global step_timer, food_spin, food_phase
    dt = time.dt

    # food animation (runs even after game over)
    if food.enabled:
        food_spin = (food_spin + 150 * dt) % 360
        food_phase += dt * 3.0
        p = food.position
        food.position = (p[0], HEAD_Y + 0.12 * math.sin(food_phase), p[2])
        food.rotation = (20, food_spin, 0)

    if game_over:
        return

    step_timer += dt
    if step_timer >= step_interval():
        step_timer = 0.0
        step()


# ---------------------------------------------------------------- start
reset_game()
app.run()
