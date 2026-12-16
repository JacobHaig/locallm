from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- scene ----------
ground = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.rgb(34, 85, 51))

for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube',
                   scale=(0.96, 0.02, 0.96),
                   y=0.01,
                   position=(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5),
                   color=color.rgb(45, 110, 65))

# border walls
wall_col = color.rgb(120, 90, 60)
Entity(model='cube', scale=(GRID + 0.6, 0.7, 0.3), y=0.25, position=(0, 0, -GRID / 2 - 0.15), color=wall_col)
Entity(model='cube', scale=(GRID + 0.6, 0.7, 0.3), y=0.25, position=(0, 0,  GRID / 2 + 0.15), color=wall_col)
Entity(model='cube', scale=(0.3, 0.7, GRID + 0.6), y=0.25, position=(-GRID / 2 - 0.15, 0, 0), color=wall_col)
Entity(model='cube', scale=(0.3, 0.7, GRID + 0.6), y=0.25, position=( GRID / 2 + 0.15, 0, 0), color=wall_col)

camera.position = (0, 24, -19)
camera.rotation = (54, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, origin=(-0.5, 0.5), color=color.white)
msg_text = Text(text='', position=(0, 0), scale=4, origin=(0, 0), color=color.yellow)

# ---------- state ----------
DIRS = {
    'arrow up': (0, 1), 'w': (0, 1),
    'arrow down': (0, -1), 's': (0, -1),
    'arrow left': (-1, 0), 'a': (-1, 0),
    'arrow right': (1, 0), 'd': (1, 0),
}

segments = []          # list of Entity, head first
cells = []             # list of (x, z) grid coords, head first
food_cell = None
food_ent = None
direction = (1, 0)
pending_dir = None
score = 0
interval = 0.18
timer = 0.0
game_over = False


def cell_to_world(c):
    return (c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)


def spawn_food():
    global food_cell, food_ent
    occupied = set(cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        return
    food_cell = random.choice(free)
    if food_ent:
        destroy(food_ent)
    food_ent = Entity(model='cube', scale=0.75, color=color.red, position=cell_to_world(food_cell))


def reset():
    global segments, cells, food_cell, food_ent, direction, pending_dir
    global score, interval, timer, game_over
    for e in segments:
        destroy(e)
    if food_ent:
        destroy(food_ent)
    segments, cells, food_ent = [], [], None
    direction, pending_dir = (1, 0), None
    score, interval, timer = 0, 0.18, 0.0
    game_over = False
    score_text.text = 'Score: 0'
    msg_text.text = ''
    for c in [(10, 10), (9, 10), (8, 10)]:
        cells.append(c)
        segments.append(Entity(model='cube', position=cell_to_world(c),
                               scale=(0.9, 0.9, 0.9), color=color.green))
    spawn_food()


def step():
    global direction, pending_dir, score, interval, timer, game_over
    if pending_dir:
        direction = pending_dir
    hx, hz = cells[0]
    dx, dz = direction
    nx, nz = hx + dx, hz + dz
    ate = (nx, nz) == food_cell

    body = set(cells)
    if not ate:
        body.discard(cells[-1])

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
        game_over = True
        msg_text.text = 'GAME OVER\nPress R to restart'
        return

    cells.insert(0, (nx, nz))
    segments.insert(0, Entity(model='cube', position=cell_to_world((nx, nz)),
                              scale=(0.9, 0.9, 0.9), color=color.green))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(0.06, interval - 0.006)
        spawn_food()
    else:
        destroy(segments.pop())


def update():
    global timer, pending_dir
    for key, d in DIRS.items():
        if held_keys[key]:
            ref = pending_dir or direction
            if not (d[0] == -ref[0] and d[1] == -ref[1]):
                pending_dir = d

    if held_keys['r']:
        reset()
        return

    if game_over:
        return

    timer += time.dt
    if timer >= interval:
        timer = 0.0
        step()

    if food_ent:
        food_ent.rotation_y += 120 * time.dt
        food_ent.y = 0.5 + 0.12 * sin(time.time() * 5)


reset()
app.run()
