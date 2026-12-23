from ursina import *
import random
import math

GRID = 20
HALF = GRID / 2.0

app = Ursina()
window.title = '3D Snake'

# --- camera looking down at the board at an angle ---
camera = Camera(position=(0, 24, -20), rotation=(50, 0, 0), fov=60)

# --- board: checkerboard tiles ---
for x in range(GRID):
    for z in range(GRID):
        c = color.rgb(70, 140, 70) if (x + z) % 2 == 0 else color.rgb(55, 115, 55)
        Entity(model='cube', scale=(1, 0.05, 1),
               position=(x - HALF + 0.5, 0, z - HALF + 0.5), color=c)

# --- walls ---
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -HALF - 0.5), color=color.gray)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, HALF + 0.5), color=color.gray)
Entity(model='cube', scale=(1, 1, GRID), position=(-HALF - 0.5, 0.5, 0), color=color.gray)
Entity(model='cube', scale=(1, 1, GRID), position=(HALF + 0.5, 0.5, 0), color=color.gray)

# --- UI ---
score_text = Text('Score: 0', position=(-0.87, 0.45), origin=(0, 0), scale=1.6, color=color.white)
hint_text = Text('Arrows / WASD to move', position=(-0.87, -0.45), origin=(0, 0), scale=1.0, color=color.gray)
overlay = Text('', position=(0, 0), origin=(0, 0), scale=2.5, color=color.red)
overlay.enabled = False

# --- game state ---
snake_cells = []      # head first, list of (gx, gz)
snake_bodies = []     # matching cube entities, head first
direction = (1, 0)
dir_queue = []
food_cell = (0, 0)
score = 0
step_time = 0.22
move_timer = 0.0
is_game_over = False

food = Entity(model='cube', scale=0.8, color=color.red, position=(0, 0.5, 0))


def cell_pos(cell):
    gx, gz = cell
    return (gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def init_snake():
    global snake_cells, snake_bodies, direction, dir_queue
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    snake_bodies = []
    direction = (1, 0)
    dir_queue = []
    for i, cell in enumerate(snake_cells):
        e = Entity(model='cube', scale=0.95, position=cell_pos(cell),
                   color=color.green if i == 0 else color.rgb(25, 150, 60))
        snake_bodies.append(e)


def spawn_food():
    global food_cell
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game(True)
        return
    food_cell = random.choice(free)
    food.position = cell_pos(food_cell)


def try_dir(d):
    last = dir_queue[-1] if dir_queue else direction
    if (d[0] == -last[0] and d[1] == -last[1]) or d == last:
        return
    if len(dir_queue) < 2:
        dir_queue.append(d)


def do_step():
    global direction, score, step_time
    if dir_queue:
        direction = dir_queue.pop(0)

    hx, hz = snake_cells[0]
    dx, dz = direction
    nx, nz = hx + dx, hz + dz

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game(False)
        return

    new_cell = (nx, nz)
    eating = (new_cell == food_cell)

    # self collision (tail cell frees up unless we grow this step)
    body = snake_cells if eating else snake_cells[:-1]
    if new_cell in body:
        end_game(False)
        return

    snake_cells.insert(0, new_cell)
    seg = Entity(model='cube', scale=0.95, position=cell_pos(new_cell), color=color.green)
    snake_bodies.insert(0, seg)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.08, 0.22 - score * 0.005)  # speed increases gradually
        spawn_food()
    else:
        old = snake_bodies.pop()
        destroy(old)

    for i, s in enumerate(snake_bodies):
        s.color = color.green if i == 0 else color.rgb(25, 150, 60)


def end_game(win):
    global is_game_over
    is_game_over = True
    overlay.text = 'YOU WIN!  Press R to restart' if win else 'GAME OVER  -  Press R to restart'
    overlay.enabled = True


def restart():
    global score, step_time, move_timer, is_game_over
    for e in snake_bodies:
        destroy(e)
    score = 0
    step_time = 0.22
    move_timer = 0.0
    is_game_over = False
    score_text.text = 'Score: 0'
    overlay.text = ''
    overlay.enabled = False
    init_snake()
    spawn_food()


KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    if key == 'escape':
        application.quit()
    if key == 'r' and is_game_over:
        restart()
        return
    if is_game_over:
        return
    d = KEYMAP.get(key)
    if d:
        try_dir(d)


def update():
    global move_timer
    if is_game_over:
        return
    move_timer += time.dt
    if move_timer >= step_time:
        move_timer = 0.0
        do_step()
    food.y = 0.5 + math.sin(time.time() * 4) * 0.15


init_snake()
spawn_food()

app.run()
