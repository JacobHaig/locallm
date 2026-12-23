"""
3D Snake - single file, Ursina engine  (pip install ursina)

Controls:
    Arrow keys / WASD  -> steer the snake
    R                  -> restart at any time
"""

from ursina import *
import random
import math
import time as pytime

# ------------------------------------------------------------------ config
GRID       = 20                      # 20 x 20 board
OFF        = (GRID - 1) / 2.0        # keeps the board centred on the origin
BODY_Y     = 0.5                     # height of a snake segment
START_TICK = 0.28                    # seconds per step at score 0
MIN_TICK   = 0.08                    # fastest allowed step
ACCEL      = 0.012                   # speed gained per food eaten
MAX_BUFFER = 2                       # buffered direction changes

# ------------------------------------------------------------------ window / camera
app = Ursina()
window.title = '3D Snake  (WASD / Arrows  -  R restart)'
window.size = (1280, 760)
window.color = color.rgb(15, 17, 24)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 21, -18.5)     # looking down at an angle
camera.rotation = (47, 0, 0)

AmbientLight(color=color.rgb(0.45, 0.48, 0.55))
DirectionalLight(direction=Vec3(-0.5, -1.0, -0.4))

# ------------------------------------------------------------------ helpers
def cell_pos(x, z, y=BODY_Y):
    """Grid cell (x, z) -> world position."""
    return Vec3(x - OFF, y, z - OFF)

def seg_color(i, n):
    """Bright green head fading to dark green at the tail."""
    if i == 0:
        return color.lime
    t = i / max(n - 1, 1)
    a = (70, 225, 110)
    b = (18, 110, 70)
    return color.rgb(int(a[0] + (b[0] - a[0]) * t),
                     int(a[1] + (b[1] - a[1]) * t),
                     int(a[2] + (b[2] - a[2]) * t))

YAW = {(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): -90}

# ------------------------------------------------------------------ scenery
Entity(model='cube', scale=(70, 0.2, 70), position=(0, -0.35, 0),
       color=color.rgb(22, 26, 34))                       # ground

tile_a = color.rgb(44, 58, 50)                            # checkerboard tiles
tile_b = color.rgb(58, 76, 66)
for x in range(GRID):
    for z in range(GRID):
        Entity(model='cube', scale=(1, 0.1, 1),
               position=(x - OFF, -0.05, z - OFF),
               color=tile_a if (x + z) % 2 == 0 else tile_b)

wall_col = color.rgb(150, 82, 58)                         # border walls
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -OFF - 1), color=wall_col)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5,  OFF + 1), color=wall_col)
Entity(model='cube', scale=(1, 1, GRID), position=(-OFF - 1, 0.5, 0), color=wall_col)
Entity(model='cube', scale=(1, 1, GRID), position=( OFF + 1, 0.5, 0), color=wall_col)

# ------------------------------------------------------------------ ui
score_text = Text(text='SCORE 0', position=(-0.90, 0.45), scale=1.4,
                  color=color.white, anchor_x='left', anchor_y='top')
speed_text = Text(text='SPEED 1.0', position=(0.90, 0.45), scale=1.2,
                  color=color.white, anchor_x='right', anchor_y='top')
hint_text  = Text(text='WASD / Arrow keys: turn     R: restart',
                  position=(-0.90, -0.45), scale=1.0,
                  color=color.gray, anchor_x='left', anchor_y='bottom')
over_text  = Text(text='', position=(0, 0), scale=2.0,
                  color=color.rgb(255, 120, 120), anchor_x='center', anchor_y='center')

# ------------------------------------------------------------------ game state
snake       = []          # Entity list, index 0 = head
cells       = []          # (x, z) grid coords, index 0 = head
direction   = (1, 0)      # current committed direction
dir_queue   = []          # buffered steering inputs
food        = None
food_cell   = None
score       = 0
alive       = True
tick        = START_TICK
timer       = 0.0

KEYS = {
    'up arrow':    (0, 1),   'w': (0, 1),
    'down arrow':  (0, -1),  's': (0, -1),
    'left arrow':  (-1, 0),  'a': (-1, 0),
    'right arrow': (1, 0),   'd': (1, 0),
}


# ------------------------------------------------------------------ pieces
def add_eyes(head):
    for sx in (0.24, -0.24):
        Entity(model='cube', scale=(0.16, 0.14, 0.14), position=(sx, 0.20, 0.30),
               color=color.white, parent=head)
        Entity(model='cube', scale=(0.08, 0.07, 0.07), position=(sx, 0.20, 0.37),
               color=color.black, parent=head)


def spawn_food():
    global food, food_cell
    occupied = set(cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        food_cell = None
        if food is not None:
            food.destroy()
            food = None
        alive = False
        over_text.text = 'BOARD FULL - YOU WIN!   (R to play again)'
        return
    food_cell = random.choice(free)
    if food is not None:
        food.destroy()
    food = Entity(model='cube', scale=0.8,
                  color=color.rgb(235, 70, 60),
                  position=cell_pos(food_cell[0], food_cell[1], 0.62))


def recolor():
    n = len(snake)
    for i, seg in enumerate(snake):
        seg.color = seg_color(i, n)


def reset():
    global direction, dir_queue, score, alive, tick, timer
    for seg in snake:
        seg.destroy()
    snake.clear()
    cells.clear()
    dir_queue = []
    direction = (1, 0)
    score = 0
    alive = True
    tick = START_TICK
    timer = 0.0

    mid = GRID // 2
    hx, hz = mid, mid
    head = Entity(model='cube', scale=0.92, color=color.lime, position=cell_pos(hx, hz))
    add_eyes(head)
    head.rotation_y = YAW[direction]
    snake.append(head)
    cells.append((hx, hz))

    for cx in (mid - 1, mid - 2):
        seg = Entity(model='cube', scale=0.90, color=color.green, position=cell_pos(cx, hz))
        snake.append(seg)
        cells.append((cx, hz))

    spawn_food()
    score_text.text = 'SCORE 0'
    speed_text.text = 'SPEED 1.0'
    over_text.text = ''


def game_over():
    global alive
    alive = False
    for seg in snake:
        seg.color = color.rgb(200, 70, 70)
    over_text.text = 'GAME OVER   -   press  R  to play again'


# ------------------------------------------------------------------ simulation
def step():
    global direction, score, alive, tick

    if dir_queue:
        direction = dir_queue.pop(0)

    dx, dz = direction
    hx, hz = cells[0]
    nx, nz = hx + dx, hz + dz

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        return game_over()

    eating = ((nx, nz) == food_cell)
    body = cells if eating else cells[:-1]      # tail vacates its cell unless we eat
    if (nx, nz) in body:
        return game_over()

    # grow the head
    head = Entity(model='cube', scale=0.92, color=color.lime,
                  position=cell_pos(nx, nz, BODY_Y))
    add_eyes(head)
    head.rotation_y = YAW[direction]
    snake.insert(0, head)
    cells.insert(0, (nx, nz))

    if eating:
        score += 1
        tick = max(MIN_TICK, START_TICK - score * ACCEL)
        score_text.text = 'SCORE %d' % score
        speed_text.text = 'SPEED %.1f' % (START_TICK / tick)
        spawn_food()
    else:
        tail = snake.pop()
        cells.pop()
        tail.destroy()

    recolor()


# ------------------------------------------------------------------ input
def input(key):
    global direction
    if key == 'r':
        reset()
        return
    if key in KEYS and alive:
        last = dir_queue[-1] if dir_queue else direction
        d = KEYS[key]
        if d == last or d == (-last[0], -last[1]):      # same / 180 degree turn
            return
        if len(dir_queue) < MAX_BUFFER:
            dir_queue.append(d)


# ------------------------------------------------------------------ main loop
last_time = pytime.time()


def update():
    global timer, last_time

    now = pytime.time()
    dt = min(now - last_time, 0.25)
    last_time = now

    if food is not None:
        food.rotation_y += 120 * dt
        food.y = 0.62 + math.sin(now * 3.0) * 0.12

    if alive:
        timer += dt
        while timer >= tick and alive:
            timer -= tick
            step()
        if not alive:
            timer = 0.0
    else:
        timer = 0.0


reset()
app.run()
