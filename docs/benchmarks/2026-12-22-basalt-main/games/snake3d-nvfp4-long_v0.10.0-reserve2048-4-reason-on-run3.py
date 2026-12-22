from ursina import *
import random

# ------------------------------------------------------------------ settings
GRID          = 20        # board is GRID x GRID cells
OFF           = (GRID - 1) / 2.0          # cell -> world offset (9.5)
START_LEN     = 4
BASE_STEP     = 0.18      # seconds per move at the beginning
STEP_DECREASE = 0.006     # speed up per food eaten
MIN_STEP      = 0.06      # fastest allowed step time

# ------------------------------------------------------------------ app / scene
app = Ursina()
window.title = '3D Snake  -  Ursina'
window.size = (1280, 720)
window.color = Color(0.03, 0.04, 0.07)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 18, -18)
camera.rotation = (45, 0, 0)
camera.fov = 60

DirectionalLight(rotation=(55, -30, 0), color=Color(1, 1, 0.93), shadows=True)
DirectionalLight(rotation=(-40, 150, 0), color=Color(0.35, 0.42, 0.6))

# ---- board -----------------------------------------------------------------
def build_board():
    Entity(model='cube', position=(0, -0.35, 0),
           scale=(GRID + 1.6, 0.6, GRID + 1.6), color=Color(0.07, 0.08, 0.12))
    Entity(model='cube', position=(0, -0.01, 0),
           scale=(GRID, 0.04, GRID), color=Color(0.12, 0.14, 0.21))
    line = Color(0.24, 0.29, 0.42)
    for i in range(GRID + 1):
        p = -GRID / 2 + i
        Entity(model='cube', position=(p, 0.03, 0), scale=(0.035, 0.02, GRID), color=line)
        Entity(model='cube', position=(0, 0.03, p), scale=(GRID, 0.02, 0.035), color=line)
    wall, t, h = Color(0.95, 0.33, 0.42), 0.6, 0.35
    z = GRID / 2 + t / 2
    Entity(model='cube', position=(0, h / 2, -z), scale=(GRID + 2 * t, h, t), color=wall)
    Entity(model='cube', position=(0, h / 2,  z), scale=(GRID + 2 * t, h, t), color=wall)
    Entity(model='cube', position=(-z, h / 2, 0), scale=(t, h, GRID), color=wall)
    Entity(model='cube', position=( z, h / 2, 0), scale=(t, h, GRID), color=wall)

build_board()

# ------------------------------------------------------------------ hud
score_text = Text('SCORE  0', parent=camera.ui, position=(-0.88, 0.45),
                  scale=1.6, color=color.white)
speed_text = Text('SPEED  1', parent=camera.ui, position=(-0.88, 0.39),
                  scale=1.0, color=Color(0.65, 0.9, 1))
best_text  = Text('BEST  0', parent=camera.ui, position=(-0.88, 0.34),
                  scale=1.0, color=Color(1, 0.85, 0.5))
help_text  = Text('ARROWS / WASD to steer      R to restart',
                  parent=camera.ui, position=(-0.24, -0.47),
                  scale=0.95, color=Color(0.6, 0.66, 0.78))
over_text  = Text('GAME OVER', parent=camera.ui, position=(-0.20, 0.06),
                  scale=2.6, color=Color(1, 0.35, 0.4))
sub_text   = Text('press  R  to restart', parent=camera.ui, position=(-0.19, -0.03),
                  scale=1.3, color=color.white)
over_text.enabled = False
sub_text.enabled = False

# ------------------------------------------------------------------ helpers
def cell_pos(c, r, y=0.5):
    return Vec3(c - OFF, y, r - OFF)

def segment_color(index):
    t = min(index / 24.0, 1.0)
    return Color(lerp(0.18, 0.06, t), lerp(0.85, 0.52, t), lerp(0.32, 0.24, t))

def yaw_for(direction):
    dx, dz = direction
    if dx > 0:  return 90
    if dx < 0:  return -90
    if dz < 0:  return 180
    return 0

def make_segment(cell, direction, is_head=False):
    e = Entity(model='cube', scale=(0.94, 0.94, 0.94),
               position=cell_pos(cell[0], cell[1]),
               color=color.white if is_head else segment_color(0))
    if is_head:
        e.color = Color(0.55, 1, 0.45)
        e.rotation_y = yaw_for(direction)
        for sx in (-0.22, 0.22):
            Entity(model='cube', scale=(0.17, 0.1, 0.17),
                   position=(sx, 0.5, 0.28), color=Color(0.05, 0.05, 0.08), parent=e)
    return e

def destroy_segment(e):
    for child in list(e.children):
        destroy(child)
    destroy(e)

def spawn_food():
    global food, food_cell
    taken = set(snake_cells)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in taken]
    if not free:
        end_game(win=True)
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.66, color=Color(1, 0.28, 0.38))
    food.position = cell_pos(food_cell[0], food_cell[1], 0.6)

# ------------------------------------------------------------------ state
snake_cells  = []
snake_parts  = []
food         = None
food_cell    = None
direction    = (1, 0)
next_dir     = (1, 0)
score        = 0
best         = 0
step_interval = BASE_STEP
step_timer   = 0.0
game_over    = False

def refresh_hud():
    score_text.text = 'SCORE  %d' % score
    speed_text.text = 'SPEED  %d' % (1 + int((BASE_STEP - step_interval) / STEP_DECREASE))
    best_text.text  = 'BEST  %d' % best

def new_game():
    global direction, next_dir, score, step_interval, step_timer, game_over, food
    for e in snake_parts:
        destroy_segment(e)
    snake_parts = []
    if food is not None:
        destroy(food)
        food = None
    direction = next_dir = (1, 0)
    score = 0
    step_interval = BASE_STEP
    step_timer = 0.0
    game_over = False
    over_text.enabled = False
    sub_text.enabled = False
    snake_cells = [(7, 10), (6, 10), (5, 10), (4, 10)]
    for i, cell in enumerate(snake_cells):
        snake_parts.append(make_segment(cell, direction, is_head=(i == 0)))
    spawn_food()
    refresh_hud()

def end_game(win=False):
    global game_over, best
    game_over = True
    best = max(best, score)
    over_text.text = 'YOU WIN!' if win else 'GAME OVER'
    sub_text.text  = 'press  R  to restart'
    over_text.enabled = True
    sub_text.enabled = True
    refresh_hud()

def step():
    global direction, next_dir, score, step_interval, step_timer, game_over
    direction = next_dir
    dx, dz = direction
    hc, hr = snake_cells[0]
    nc, nr = hc + dx, hr + dz

    if not (0 <= nc < GRID and 0 <= nr < GRID):      # wall
        end_game()
        return

    grows = ((nc, nr) == food_cell)
    check = list(snake_cells) if grows else snake_cells[:-1]
    if (nc, nr) in check:                            # self
        end_game()
        return

    # move the entities along
    old_head = snake_parts[0]
    old_head.color = segment_color(1)
    for i, e in enumerate(snake_parts[1:], start=1):
        e.color = segment_color(i + 1)

    head = make_segment((nc, nr), direction, is_head=True)
    snake_parts.insert(0, head)
    snake_cells.insert(0, (nc, nr))

    if grows:
        score += 1
        best = max(best, score)
        step_interval = max(MIN_STEP, step_interval - STEP_DECREASE)
        refresh_hud()
        spawn_food()
    else:
        dead = snake_parts.pop()
        snake_cells.pop()
        destroy_segment(dead)

# ------------------------------------------------------------------ input
KEY_DIRS = {
    'w': (0, 1),  'up arrow': (0, 1),
    's': (0, -1), 'down arrow': (0, -1),
    'a': (-1, 0), 'left arrow': (-1, 0),
    'd': (1, 0),  'right arrow': (1, 0),
}

def queue_direction():
    global next_dir
    if next_dir != direction:          # one turn per step
        return
    for key, d in KEY_DIRS.items():
        if key in held_keys:
            if d != (-direction[0], -direction[1]):
                next_dir = d
            break

def input(key):
    if key in ('r', 'r down', 'r up'):
        new_game()

# ------------------------------------------------------------------ loop
def update():
    global step_timer
    if food is not None:
        food.rotation_y += time.dt * 120
        food.rotation_x = 25
        food.y = 0.6 + math.sin(time.real_time * 4) * 0.1

    if game_over:
        return

    queue_direction()
    step_timer += time.dt
    while step_timer >= step_interval and not game_over:
        step_timer -= step_interval
        if not game_over:
            step()

new_game()
app.run()
