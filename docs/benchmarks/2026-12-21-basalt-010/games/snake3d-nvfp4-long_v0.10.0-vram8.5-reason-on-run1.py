from ursina import *
import random
from collections import deque

GRID = 20
OFF = (GRID - 1) / 2

def cell_pos(cell):
    x, z = cell
    return Vec3(x - OFF, 0.5, z - OFF)

app = Ursina()
window.title = '3D Snake'
window.borderless = False

# ---------------- Scene ----------------
board = Entity(model='plane', scale=GRID, color=color.hex('#3a7d44'))

wall_color = color.hex('#8b5a2b')
wall_defs = [
    ((0, 0.4,  GRID / 2 + 0.25), (GRID + 1, 0.8, 0.5)),
    ((0, 0.4, -GRID / 2 - 0.25), (GRID + 1, 0.8, 0.5)),
    (( GRID / 2 + 0.25, 0.4, 0), (0.5, 0.8, GRID + 1)),
    ((-GRID / 2 - 0.25, 0.4, 0), (0.5, 0.8, GRID + 1)),
]
for pos, sc in wall_defs:
    Entity(model='cube', position=pos, scale=sc, color=wall_color)

camera.position = (0, 26, 22)
camera.rotation = (50, 0, 0)

DirectionalLight(y=10, rotation=(50, -30, 0), shadows=False)

# ---------------- UI ----------------
score_text = Text('Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
hint_text = Text('Steer with WASD / Arrow keys', position=(-0.85, -0.45), scale=1.2, color=color.white)
over_text = Text('GAME OVER\nPress R to restart', origin=(0, 0), position=(0, 0),
                 scale=2.5, color=color.red, visible=False)

# ---------------- Game state ----------------
snake_cells = []
snake_body = []
snake_dir = (1, 0)
dir_queue = deque()
score = 0
alive = True
food = None
food_cell = None
step_timer = 0.0

HEAD_COLOR = color.hex('#7cfc00')
BODY_COLOR = color.hex('#228b22')
DEAD_COLOR = color.hex('#cc3333')


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        die()
        return
    food_cell = random.choice(free)
    if food is not None:
        destroy(food)
    food = Entity(model='cube', scale=0.9, position=cell_pos(food_cell),
                  color=color.hex('#ff3b3b'))


def queue_dir(d):
    last = dir_queue[-1] if dir_queue else snake_dir
    if d != last and (d[0] != -last[0] or d[1] != -last[1]):
        if len(dir_queue) < 3:
            dir_queue.append(d)


def handle_input():
    if held_keys['up arrow'] or held_keys['w']:
        queue_dir((0, -1))
    elif held_keys['down arrow'] or held_keys['s']:
        queue_dir((0, 1))
    elif held_keys['left arrow'] or held_keys['a']:
        queue_dir((-1, 0))
    elif held_keys['right arrow'] or held_keys['d']:
        queue_dir((1, 0))


def rebuild_visuals():
    while len(snake_body) < len(snake_cells):
        snake_body.append(Entity(model='cube', scale=(0.95, 0.95, 0.95)))
    for i, (e, c) in enumerate(zip(snake_body, snake_cells)):
        e.position = cell_pos(c)
        e.color = DEAD_COLOR if not alive else (HEAD_COLOR if i == 0 else BODY_COLOR)


def step():
    global snake_dir, score, alive
    if dir_queue:
        snake_dir = dir_queue.popleft()

    hx, hz = snake_cells[0]
    nx, nz = hx + snake_dir[0], hz + snake_dir[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake_cells:
        die()
        return

    snake_cells.insert(0, (nx, nz))

    if (nx, nz) == food_cell:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake_cells.pop()

    rebuild_visuals()


def die():
    global alive
    alive = False
    over_text.visible = True
    rebuild_visuals()


def restart():
    global snake_cells, snake_dir, score, alive, step_timer
    score_text.text = 'Score: 0'
    over_text.visible = False
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    snake_dir = (1, 0)
    dir_queue.clear()
    score = 0
    alive = True
    step_timer = 0.0
    rebuild_visuals()
    spawn_food()


def update():
    global step_timer
    handle_input()

    if not alive:
        if held_keys['r']:
            restart()
        return

    if food is not None:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + 0.12 * math_sin(time.time() * 3)

    step_timer += time.dt
    interval = max(0.07, 0.20 - score * 0.004)
    if step_timer >= interval:
        step_timer = 0.0
        step()


def math_sin(x):
    from math import sin
    return sin(x)


restart()
app.run()
