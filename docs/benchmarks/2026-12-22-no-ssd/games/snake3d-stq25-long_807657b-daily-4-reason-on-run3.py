"""
3D Snake - single file game built with the Ursina engine.

    pip install ursina
    python snake3d.py

Steer with the arrow keys or WASD.  Eat the red cube to grow.
Crash into a wall or into yourself and it is game over - press R to restart.
"""

from ursina import *
import random


# ------------------------------------------------------------------ config
GRID      = 20                     # 20 x 20 board
CELL      = 1.0
HALF      = (GRID - 1) / 2.0       # centre of the board, in cells
EDGE      = HALF + CELL / 2.0      # distance from centre to board edge (10)
BASE_STEP = 0.22                   # seconds per move at the beginning
MIN_STEP  = 0.075                  # fastest move allowed
WALL_T    = 0.6                    # wall thickness
WALL_H    = 0.7                    # wall height

app = Ursina(title='3D Snake')

# ------------------------------------------------------------------ camera
# placed on the +z side of the board so that +x is screen-right and -z is
# screen-up (i.e. the keys feel natural)
camera.position = (0, 22, 20)
camera.look_at(Vec3(0, 0, 0))
camera.field_of_view = 55

Entity(model='directional light', rotation=(55, -35, 0), color=color.color(1, .85, .7))
Entity(model='directional light', rotation=(20, 150, 0), color=color.color(.25, .3, .4))

# ------------------------------------------------------------------ board
Entity(model='plane', scale=(GRID + 3, 1, GRID + 3), color=color.rgb(28, 34, 48),
       position=(0, 0, 0))

# faint grid so every cell can be read
for i in range(GRID + 1):
    p = -GRID / 2.0 + i
    Entity(model='cube', position=(p, 0.03, 0), scale=(0.05, 0.02, GRID),
           color=color.gray(0.32))
    Entity(model='cube', position=(0, 0.03, p), scale=(GRID, 0.02, 0.05),
           color=color.gray(0.32))

# walls (the deadly border)
wall_len = GRID + 2 * WALL_T
wall_col = color.rgb(155, 60, 72)
for pos, scale in (
        ((0, WALL_H / 2, -(EDGE + WALL_T / 2)), (wall_len, WALL_H, WALL_T)),
        ((0, WALL_H / 2,  (EDGE + WALL_T / 2)), (wall_len, WALL_H, WALL_T)),
        ((-(EDGE + WALL_T / 2), WALL_H / 2, 0),  (WALL_T, WALL_H, wall_len)),
        (( (EDGE + WALL_T / 2), WALL_H / 2, 0),  (WALL_T, WALL_H, wall_len))):
    Entity(model='cube', position=pos, scale=scale, color=wall_col)

# ------------------------------------------------------------------ hud
hud = Hud()

score_text = Text(text='', parent=hud, position=(-0.86, 0.45), scale=1.8,
                  color=color.white)
speed_text = Text(text='', parent=hud, position=(-0.86, 0.38), scale=1.3,
                  color=color.gray(0.75))
hint_text = Text(text='Arrows / WASD : steer      R : restart', parent=hud,
                 position=(-0.86, -0.45), scale=1.3, color=color.gray(0.7))
over_text = Text(text='', parent=hud, position=(0, 0.32), origin=(0, 0),
                 scale=2.6, color=color.rgb(240, 80, 80))

# ------------------------------------------------------------------ state
snake = []
segments = []
food = None
food_entity = None
direction = (0, -1)        # (dx, dz) on the grid, -1 z = "up" on screen
queued = None
score = 0
step_time = BASE_STEP
timer = 0.0
clock = 0.0
alive = True


def cell_world(gx, gz):
    """grid cell -> world position"""
    return Vec3((gx - HALF) * CELL, 0.5, (gz - HALF) * CELL)


def make_segment(gx, gz, head=False):
    return Entity(model='cube', scale=(0.92, 0.92, 0.92), position=cell_world(gx, gz),
                  color=color.rgb(70, 230, 130) if head else color.rgb(38, 165, 92))


def refresh_hud():
    score_text.text = 'SCORE  {}'.format(score)
    speed_text.text = 'length {}    speed {:0.1f}'.format(len(snake), BASE_STEP / step_time)


def spawn_food():
    """food appears on a random free cell"""
    global food, food_entity
    taken = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
    if not free:
        end_game('board full - you win!')
        return
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.7, position=cell_world(*food),
                             color=color.rgb(235, 85, 85))
    else:
        food_entity.position = cell_world(*food)


def start_game():
    global snake, segments, food, food_entity, direction, queued
    global score, step_time, timer, alive
    for s in segments:
        s.destroy()
    segments = []
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None

    middle = GRID // 2
    snake = [(middle, middle), (middle, middle + 1), (middle, middle + 2)]
    for i, (gx, gz) in enumerate(snake):
        segments.append(make_segment(gx, gz, head=(i == 0)))

    direction = (0, -1)
    queued = None
    score = 0
    step_time = BASE_STEP
    timer = 0.0
    alive = True
    food = None
    over_text.text = ''
    spawn_food()
    refresh_hud()


def end_game(reason):
    global alive
    alive = False
    over_text.text = 'GAME OVER   {}   -   press R to restart'.format(reason)


def turn(dx, dz):
    global queued
    if not alive:
        return
    if (dx, dz) == (-direction[0], -direction[1]):
        return                                  # never reverse into your own neck
    if len(snake) == 1 and (dx, dz) == direction:
        return
    queued = (dx, dz)


def sync_segments():
    for i, seg in enumerate(segments):
        seg.position = cell_world(*snake[i])


def step():
    global direction, queued, score, step_time, alive

    if queued is not None:
        direction = queued
        queued = None

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game('you hit a wall')
        return

    eating = (food is not None and (nx, nz) == food)
    body = snake if eating else snake[:-1]      # tail cell frees up this move
    if (nx, nz) in body:
        end_game('you crashed into yourself')
        return

    snake.insert(0, (nx, nz))

    if eating:
        score += 1
        segments.append(make_segment(snake[-1][0], snake[-1][1]))
        step_time = max(MIN_STEP, BASE_STEP - score * 0.006)   # speed goes up
        spawn_food()
    else:
        segments.pop().destroy()

    sync_segments()
    refresh_hud()


# ------------------------------------------------------------------ input
def input(key):
    if key in ('up arrow', 'w'):
        turn(0, -1)
    elif key in ('down arrow', 's'):
        turn(0, 1)
    elif key in ('left arrow', 'a'):
        turn(-1, 0)
    elif key in ('right arrow', 'd'):
        turn(1, 0)
    elif key == 'r':
        start_game()


# ------------------------------------------------------------------ loop
def update():
    global timer, clock

    clock += time.dt

    if food_entity is not None:
        food_entity.rotation_y += 150 * time.dt
        food_entity.rotation_x = 25
        food_entity.position.y = 0.55 + 0.12 * (0.5 + 0.5 * sin(clock * 4))

    if not alive:
        return

    timer += time.dt
    while alive and timer >= step_time:
        timer -= step_time
        step()


start_game()

if __name__ == '__main__':
    app.run()
