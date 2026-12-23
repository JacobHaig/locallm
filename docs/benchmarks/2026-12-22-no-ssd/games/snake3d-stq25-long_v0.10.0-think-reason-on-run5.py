import math
import random

from ursina import *

# ---------------------------------------------------------------- config ---
GRID = 20                 # board is GRID x GRID cells
CELL = 1.0                # world size of one cell
OFF = (GRID - 1) / 2.0    # so that cell 0 sits at -9.5 ... cell 19 at +9.5
BASE_DELAY = 0.20         # seconds per step at score 0
MIN_DELAY = 0.055         # fastest allowed step
SPEEDUP = 0.005           # seconds shaved off per eaten food

app = Ursina()

try:
    window.title = '3D Snake'
    window.color = color.rgb(16, 18, 26)
except Exception:
    pass
try:
    window.exit_button.visible = False
    window.fps_counter.enabled = False
except Exception:
    pass

# ---------------------------------------------------------------- camera ---
camera.position = (0, 22, -22)
camera.fov = 70
camera.look_at(Vec3(0, 0, 0))

light = DirectionalLight()
light.rotation = (55, -30, 0)

# ------------------------------------------------------------------ board ---
Entity(model='plane', scale=(GRID * CELL, GRID * CELL),
       position=(0, 0, 0), color=color.rgb(46, 56, 76))

LINE_COLOR = color.rgb(82, 94, 118)
for i in range(GRID + 1):
    v = i - GRID / 2.0
    Entity(model='cube', scale=(0.04, 0.02, GRID * CELL),
           position=(v, 0.02, 0), color=LINE_COLOR)
    Entity(model='cube', scale=(GRID * CELL, 0.02, 0.04),
           position=(0, 0.02, v), color=LINE_COLOR)

WALL_H = 0.8
WALL_COLOR = color.rgb(205, 95, 75)
E = GRID / 2.0
Entity(model='cube', scale=(GRID + 2, WALL_H, 1), position=(0, WALL_H / 2, -(E + 0.5)), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 2, WALL_H, 1), position=(0, WALL_H / 2, (E + 0.5)), color=WALL_COLOR)
Entity(model='cube', scale=(1, WALL_H, GRID + 2), position=(-(E + 0.5), WALL_H / 2, 0), color=WALL_COLOR)
Entity(model='cube', scale=(1, WALL_H, GRID + 2), position=((E + 0.5), WALL_H / 2, 0), color=WALL_COLOR)

food_entity = Entity(model='cube', color=color.rgb(235, 75, 75), scale=(0.8, 0.8, 0.8))

# -------------------------------------------------------------------- hud ---
hud = Text(text='SCORE: 0', position=(-0.87, 0.44), scale=1.3, color=color.white)
speed_text = Text(text='', position=(0.30, 0.44), scale=1.1, color=color.light_gray)
over_text = Text(text='', origin=(0, 0), scale=2.2, color=color.orange)
over_text.enabled = False
Text(text='ARROWS / WASD to steer   |   R to restart',
     origin=(0, 0), position=(0, -0.45), scale=1.0, color=color.gray)

# ------------------------------------------------------------------ state ---
HEAD_COLOR = color.rgb(140, 245, 140)
BODY_COLOR = color.rgb(45, 165, 95)

snake = []            # list of (x, y) grid cells, head first
segments = []         # matching list of Entities
direction = (0, 1)    # committed movement direction
pending = None        # queued turn (max one per step)
can_turn = True
food_pos = (0, 0)
score = 0
alive = True
timer = 0.0
delay = BASE_DELAY


def cell_world(x, y):
    """Convert grid cell to a world position."""
    return Vec3((x - OFF) * CELL, 0.5, (y - OFF) * CELL)


def make_segment(cell, head=False):
    return Entity(model='cube',
                  color=HEAD_COLOR if head else BODY_COLOR,
                  scale=(0.96, 0.96, 0.96),
                  position=cell_world(*cell))


def spawn_food():
    global food_pos
    taken = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in taken]
    if not free:
        food_entity.enabled = False
        game_over('BOARD FULL - YOU WIN!')
        return
    food_pos = random.choice(free)
    food_entity.position = cell_world(*food_pos)
    food_entity.enabled = True


def reset():
    global snake, segments, direction, pending, can_turn
    global score, alive, timer, delay
    for e in segments:
        destroy(e)
    segments = []
    snake = [(GRID // 2, GRID // 2 - 1), (GRID // 2, GRID // 2 - 2), (GRID // 2, GRID // 2 - 3)]
    for i, cell in enumerate(snake):
        segments.append(make_segment(cell, head=(i == 0)))
    direction = (0, 1)
    pending = None
    can_turn = True
    score = 0
    alive = True
    timer = 0.0
    delay = BASE_DELAY
    hud.text = 'SCORE: 0'
    speed_text.text = ''
    over_text.enabled = False
    spawn_food()


def game_over(reason):
    global alive
    alive = False
    over_text.text = reason + '    -    PRESS R TO RESTART'
    over_text.enabled = True


def step():
    global direction, pending, can_turn, score, delay

    if pending is not None:
        direction = pending
        pending = None
        can_turn = True

    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if not (0 <= nx < GRID and 0 <= ny < GRID):
        game_over('YOU HIT THE WALL!')
        return

    eating = (nx, ny) == food_pos
    body = snake if eating else snake[:-1]
    if (nx, ny) in body:
        game_over('YOU BIT YOURSELF!')
        return

    snake.insert(0, (nx, ny))
    segments.insert(0, make_segment((nx, ny), head=True))
    if len(segments) > 1:
        segments[1].color = BODY_COLOR   # old head becomes body

    if eating:
        score += 1
        delay = max(MIN_DELAY, BASE_DELAY - score * SPEEDUP)
        hud.text = f'SCORE: {score}'
        speed_text.text = f'SPEED: {BASE_DELAY / delay:.1f}x'
        spawn_food()
    else:
        snake.pop()
        destroy(segments.pop())


# ----------------------------------------------------------------- input ---
def input(key):
    global pending, can_turn

    if key == 'r':
        reset()
        return
    if key == 'escape':
        application.quit()
        return

    if not alive:
        return

    if key in ('up arrow', 'w'):
        d = (0, 1)
    elif key in ('down arrow', 's'):
        d = (0, -1)
    elif key in ('left arrow', 'a'):
        d = (-1, 0)
    elif key in ('right arrow', 'd'):
        d = (1, 0)
    else:
        return

    if not can_turn:
        return
    # never allow an instant 180 degree reversal
    if len(snake) > 1 and d[0] == -direction[0] and d[1] == -direction[1]:
        return

    pending = d
    can_turn = False


def update():
    if food_entity.enabled:
        food_entity.rotation_y += time.dt * 120
        s = 0.8 + 0.12 * math.sin(time.time() * 6)
        food_entity.scale = Vec3(s, s, s)

    if alive:
        timer += time.dt
        while timer >= delay and alive:
            timer -= delay
            step()


reset()
app.run()
