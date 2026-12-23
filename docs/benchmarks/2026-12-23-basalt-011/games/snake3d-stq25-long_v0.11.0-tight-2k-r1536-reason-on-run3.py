from ursina import *
import random
import time

# ---------------------------------------------------------------- config
GRID = 20                     # 20x20 board
HEAD_COLOR = color.green
BODY_COLOR = color.hex('#1e7d32')
FOOD_COLOR = color.red
KEYMAP = {
    'up arrow':   (0, 1),  'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}

# ---------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# camera looking down at an angle from the -z side of the board
camera.position = (0, 20, -20)
camera.rotation = (45, 0, 0)

# ---------------------------------------------------------------- board
Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
       color=color.hex('#3a3a3a'))
wall = color.hex('#8b0000')
for sign in (-1, 1):
    Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.2),
           position=(0, 0.3, sign * (GRID / 2 + 0.1)), color=wall)
    Entity(model='cube', scale=(0.2, 0.6, GRID + 0.4),
           position=(sign * (GRID / 2 + 0.1), 0.3, 0), color=wall)

# grid lines
line_color = color.hex('#555555')
for i in range(GRID + 1):
    Entity(model='cube', scale=(0.04, 0.02, GRID),
           position=(i - GRID / 2, 0.01, 0), color=line_color)
    Entity(model='cube', scale=(GRID, 0.02, 0.04),
           position=(0, 0.01, i - GRID / 2), color=line_color)

# ---------------------------------------------------------------- ui
score_text = Text(text='Score: 0', position=(-0.85, 0.42), scale=1.5,
                  color=color.white, parent=camera)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      scale=2.2, color=color.red, parent=camera)
game_over_text.enabled = False

# ---------------------------------------------------------------- state
snake = []
food = None
dir_vec = (0, 1)        # current movement direction (dx, dz)
pending_dir = (0, 1)    # buffered direction so quick double-turns are safe
alive = True
score = 0
last_tick = time.time()


def cell_pos(cell):
    return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


def make_segment(cell, is_head=False):
    seg = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=cell_pos(cell),
                color=HEAD_COLOR if is_head else BODY_COLOR)
    seg.cell = cell
    return seg


def spawn_snake():
    global snake
    cells = [(10, 10), (10, 9), (10, 8)]
    snake = [make_segment(c, is_head=(i == 0)) for i, c in enumerate(cells)]


def spawn_food():
    global food
    occupied = [s.cell for s in snake]
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        return  # board full, player basically won
    cell = random.choice(free)
    food = Entity(model='cube', scale=0.7, color=FOOD_COLOR,
                  position=cell_pos(cell))
    food.cell = cell


def game_over():
    global alive
    alive = False
    game_over_text.enabled = True
    for s in snake:
        destroy(s)


def restart():
    global score, alive, dir_vec, pending_dir, last_tick
    for s in snake:
        destroy(s)
    snake.clear()
    if food is not None:
        destroy(food)
    score = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    alive = True
    dir_vec = (0, 1)
    pending_dir = (0, 1)
    last_tick = time.time()
    spawn_snake()
    spawn_food()


def step():
    global dir_vec, pending_dir, score
    dir_vec = pending_dir
    hx, hz = snake[0].cell
    nx, nz = hx + dir_vec[0], hz + dir_vec[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        return game_over()

    eating = food is not None and (nx, nz) == food.cell
    body_cells = [s.cell for s in snake]

    if eating:
        if (nx, nz) in body_cells:
            return game_over()
        score += 1
        score_text.text = f'Score: {score}'
    else:
        # tail moves away this tick, so it can't be hit
        if (nx, nz) in body_cells[:-1]:
            return game_over()
        destroy(snake[-1])
        snake.pop()

    snake[0].color = BODY_COLOR          # old head becomes body
    snake.insert(0, make_segment((nx, nz), is_head=True))

    if eating:
        spawn_food()


# ---------------------------------------------------------------- input
def input(key):
    global pending_dir
    key = key.lower()
    if key == 'r' and not alive:
        restart()
        return
    if not alive or key not in KEYMAP:
        return
    d = KEYMAP[key]
    if (d[0] == -dir_vec[0] and d[1] == -dir_vec[1]):
        return  # can't reverse into yourself
    pending_dir = d


# ---------------------------------------------------------------- loop
def update():
    global last_tick
    if food is not None:
        food.rotation_y += time.dt * 120
    if not alive:
        return
    interval = max(0.06, 0.22 - score * 0.004)  # speed increases gradually
    if time.time() - last_tick >= interval:
        last_tick = time.time()
        step()


# ---------------------------------------------------------------- go
spawn_snake()
spawn_food()
app.run()
