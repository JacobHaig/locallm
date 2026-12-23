import random
import math
import time as _time

from ursina import *

# ---------------------------------------------------------------- config ----
GRID = 20                     # 20 x 20 board
HALF = (GRID - 1) / 2.0       # cell centres run from -9.5 .. 9.5
BASE_SPEED = 0.22             # seconds per step at score 0
MIN_SPEED = 0.06              # fastest allowed step time
SPEED_GAIN = 0.006            # how much faster each point makes the snake

# ------------------------------------------------------------------ app -----
app = Ursina()
window.title = '3D Snake  (Ursina)'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background.color = color.rgb(20, 24, 32)

cam = Camera()
cam.position = Vec3(0, 18, -18)
cam.fov = 65
cam.look_at(Vec3(0, 0, 0))

DirectionalLight()

# ---------------------------------------------------------------- board -----
def build_board():
    Entity(model='plane', scale=(GRID + 6, 1, GRID + 6),
           position=(0, -0.1, 0), color=color.rgb(35, 45, 35))
    for c in range(GRID):
        for r in range(GRID):
            col = color.rgb(62, 132, 62) if (c + r) % 2 == 0 else color.rgb(46, 104, 46)
            Entity(model='plane', scale=(1, 1, 1),
                   position=(c - HALF, -0.01, r - HALF), color=col)
    wall = color.rgb(125, 95, 62)
    Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.5, -HALF - 1), color=wall)
    Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.5, HALF + 1), color=wall)
    Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(-HALF - 1, 0.5, 0), color=wall)
    Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(HALF + 1, 0.5, 0), color=wall)


build_board()

# -------------------------------------------------------------- game state --
cells = []          # grid coordinates, head first
body_ents = []      # matching cubes
food_cell = None
food_ent = None
direction = (1, 0)
pending_dir = (1, 0)
score = 0
alive = True
step_timer = 0.0
anim_t = 0.0
prev_time = _time.perf_counter()

score_text = Text(text='', parent=cam.ui, position=(-0.88, 0.44), scale=1.4, color=color.white)
speed_text = Text(text='', parent=cam.ui, position=(-0.88, 0.37), scale=1.0, color=color.light_gray)
help_text = Text(text='Steer: Arrow keys / WASD     Restart: R',
                 parent=cam.ui, origin=(0, 0), position=(0, -0.46), scale=1.1, color=color.white)
over_text = Text(text='', parent=cam.ui, origin=(0, 0), scale=2.0, color=color.red, enabled=False)


def cell_center(col, row):
    return Vec3(col - HALF, 0.5, row - HALF)


def current_speed():
    return max(MIN_SPEED, BASE_SPEED - score * SPEED_GAIN)


def refresh_hud():
    score_text.text = 'Score: ' + str(score)
    speed_text.text = 'Speed: %.1f cells/sec' % (1.0 / current_speed())


def spawn_food():
    global food_cell, food_ent
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in cells]
    if food_ent is not None:
        destroy(food_ent)
        food_ent = None
    food_cell = None
    if not free:
        return
    food_cell = random.choice(free)
    food_ent = Entity(model='cube', scale=0.6,
                      position=cell_center(*food_cell) + Vec3(0, 0.15, 0),
                      color=color.rgb(235, 65, 65))


def reset():
    global cells, body_ents, direction, pending_dir, score, alive, step_timer
    for e in body_ents:
        destroy(e)
    body_ents = []
    cells = [(10, 10), (9, 10), (8, 10)]
    for c in cells:
        body_ents.append(Entity(model='cube', scale=0.9,
                                position=cell_center(*c), color=color.green))
    body_ents[0].color = color.rgb(190, 255, 120)
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    alive = True
    step_timer = 0.0
    over_text.enabled = False
    spawn_food()
    refresh_hud()


def game_over(message):
    global alive
    alive = False
    over_text.text = message + '   -   press R to restart'
    over_text.enabled = True
    if body_ents:
        body_ents[0].color = color.red


def step():
    global cells, body_ents, direction, pending_dir, score
    direction = pending_dir
    col, row = cells[0]
    nc, nr = col + direction[0], row + direction[1]

    if not (0 <= nc < GRID and 0 <= nr < GRID):
        game_over('Crashed into the wall!')
        return

    eating = (food_cell is not None and (nc, nr) == food_cell)
    body_to_check = cells if eating else cells[:-1]
    if (nc, nr) in body_to_check:
        game_over('You bit yourself!')
        return

    cells.insert(0, (nc, nr))
    if len(body_ents) > 1:
        body_ents[1].color = color.green
    head = Entity(model='cube', scale=1.0, position=cell_center(nc, nr),
                  color=color.rgb(190, 255, 120))
    body_ents.insert(0, head)

    if eating:
        score += 1
        head.scale = (1.15, 1.15, 1.15)
        refresh_hud()
        spawn_food()
        if len(cells) >= GRID * GRID:
            game_over('Board full - you win!')
    else:
        destroy(body_ents.pop())


KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    global pending_dir
    if key == 'r':
        reset()
        return
    if key in KEYMAP:
        d = KEYMAP[key]
        if (d[0] == -direction[0] and d[1] == -direction[1]):
            return                      # never reverse into yourself
        if (d[0] == -pending_dir[0] and d[1] == -pending_dir[1]):
            return
        pending_dir = d


def update():
    global step_timer, anim_t, prev_time
    now = _time.perf_counter()
    dt = min(now - prev_time, 0.1)
    prev_time = now
    anim_t += dt

    if food_ent is not None:
        food_ent.rotation_y += dt * 120
        food_ent.y = 0.65 + math.sin(anim_t * 3.5) * 0.12

    if not alive:
        return

    step_timer += dt
    if step_timer >= current_speed():
        step_timer = 0.0
        step()


reset()
app.run()
