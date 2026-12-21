from ursina import *
from collections import deque
import random
import time

# ----------------------------------------------------------------------
# 3D Snake - single file Ursina game
# ----------------------------------------------------------------------

GRID = 20                 # 20 x 20 board
HALF = (GRID - 1) / 2     # first/last cell centre offset (9.5)

app = Ursina()

window.title = '3D Snake'
window.color = color.rgb(18, 20, 28)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ----------------------------------------------------------------------
# camera : above the board, looking down at an angle towards +z
# ----------------------------------------------------------------------
cam_target = Entity(position=(0, 0, 0), enabled=False)
camera.position = (0, 24, -20)
camera.look_at(cam_target)

# ----------------------------------------------------------------------
# board, grid lines and walls
# ----------------------------------------------------------------------
board = Entity(model='cube', scale=(GRID, 0.4, GRID), position=(0, -0.2, 0),
               color=color.rgb(38, 44, 62))

line_col = color.rgb(70, 78, 100)
for i in range(GRID + 1):
    o = i - GRID / 2
    Entity(model='cube', scale=(0.06, 0.02, GRID), position=(o, 0.02, 0),
           color=line_col, collision=False)
    Entity(model='cube', scale=(GRID, 0.02, 0.06), position=(0, 0.02, o),
           color=line_col, collision=False)

wall_col = color.rgb(120, 90, 70)
Entity(model='cube', scale=(GRID + 2, 1.0, 1), position=(0, 0.5,  GRID / 2 + 0.5), color=wall_col)
Entity(model='cube', scale=(GRID + 2, 1.0, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wall_col)
Entity(model='cube', scale=(1, 1.0, GRID), position=( GRID / 2 + 0.5, 0.5, 0), color=wall_col)
Entity(model='cube', scale=(1, 1.0, GRID), position=(-GRID / 2 - 0.5, 0.5, 0), color=wall_col)

# ----------------------------------------------------------------------
# food
# ----------------------------------------------------------------------
food = Entity(model='cube', scale=0.7, color=color.rgb(230, 70, 70))

# ----------------------------------------------------------------------
# snake
# ----------------------------------------------------------------------
segments = []                 # list of Entities, index 0 == head
cells = deque()               # grid coordinates (gx, gz), front == head
direction = (0, 1)            # grid direction of travel
queued = None                 # direction buffered while the step is running
score = 0
best = 0
alive = True
step_interval = 0.20          # seconds per step (shrinks as score grows)
MIN_INTERVAL = 0.075
last_step = time.time()


def grid_to_world(gx, gz):
    return (gx - HALF, 0.5, gz - HALF)


def spawn_food():
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells]
    if not free:
        food.enabled = False
        return
    gx, gz = random.choice(free)
    food.position = grid_to_world(gx, gz)
    food.enabled = True


def reset_game():
    global score, alive, step_interval, queued, direction, last_step
    for e in segments:
        destroy(e)
    segments.clear()
    cells.clear()

    score = 0
    alive = True
    queued = None
    direction = (0, 1)
    step_interval = 0.20
    last_step = time.time()

    start = GRID // 2
    for gx in (start, start - 1, start - 2):
        e = Entity(model='cube', scale=0.9, position=grid_to_world(gx, start), color=color.green)
        segments.append(e)
        cells.append((gx, start))

    segments[0].color = color.rgb(60, 220, 110)
    spawn_food()
    update_hud()


def update_hud():
    score_text.text = f'SCORE  {score}'
    best_text.text = f'BEST  {best}'
    speed_text.text = f'SPEED  {1 / step_interval:.1f} cells/s'


def queue_direction(new_dir):
    global queued
    if not alive:
        return
    cur = queued if queued is not None else direction
    if (new_dir[0] == -cur[0] and new_dir[1] == -cur[1]):
        return                       # never reverse into your own neck
    if new_dir == cur:
        return
    queued = new_dir


def step():
    global score, best, alive, step_interval

    global direction
    if queued is not None:
        direction = queued
        queued = None

    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return

    eating = (nx, nz) == tuple(food.position.x and 0 or 0, 0)  # placeholder replaced below
    eating = False
    if food.enabled:
        fx, fz = round(food.x + HALF), round(food.z + HALF)
        eating = (nx, nz) == (fx, fz)

    # self collision (the tail cell frees up unless we are growing)
    body = list(cells)
    if not eating and body:
        body = body[:-1]
    if (nx, nz) in body:
        game_over()
        return

    e = Entity(model='cube', scale=0.9, position=grid_to_world(nx, nz),
               color=color.green if eating else color.rgb(60, 200, 110))
    segments.insert(0, e)
    cells.appendleft((nx, nz))

    if eating:
        score += 1
        best = max(best, score)
        step_interval = max(MIN_INTERVAL, 0.20 - score * 0.006)
        spawn_food()
        update_hud()
    else:
        tail = cells.pop()
        destroy(segments.pop())

    update_hud()


def game_over():
    global alive
    alive = False
    segments[0].color = color.red
    status_text.text = 'GAME OVER   -   press  R  to restart'
    update_hud()


# ----------------------------------------------------------------------
# input
# ----------------------------------------------------------------------
def input(key):
    if key in ('up arrow', 'w'):
        queue_direction((0, 1))
    elif key in ('down arrow', 's'):
        queue_direction((0, -1))
    elif key in ('left arrow', 'a'):
        queue_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        queue_direction((1, 0))
    elif key == 'r':
        status_text.text = ''
        reset_game()
    elif key == 'escape':
        application.quit()


# ----------------------------------------------------------------------
# hud
# ----------------------------------------------------------------------
score_text = Text(text='', position=(-0.86, 0.45), scale=1.6, color=color.white)
best_text = Text(text='', position=(-0.86, 0.39), scale=1.1, color=color.gray)
speed_text = Text(text='', position=(0.55, 0.45), scale=1.1, color=color.gray)
status_text = Text(text='', position=(0, -0.42), scale=1.5, color=color.orange)

reset_game()


# ----------------------------------------------------------------------
# main loop
# ----------------------------------------------------------------------
def update():
    global last_step

    if alive:
        now = time.time()
        if now - last_step >= step_interval:
            last_step = now
            step()
    else:
        last_step = time.time()

    if food.enabled:
        food.rotation_y += time.dt * 90
        food.scale = 0.7 + 0.08 * abs(sin(time.time() * 4))


app.run()
