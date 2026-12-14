from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2
BASE_SPEED = 0.28
MIN_SPEED = 0.07
SPEED_STEP = 0.95

def cell_to_pos(c):
    return Vec3(c[0] - OFF, 0.5, c[1] - OFF)

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -22)
camera.rotation = (50, 0, 0)

# ---------- board ----------
Entity(model='plane', scale=(GRID + 2, GRID + 2), color=color.hex('#151525'), y=-0.05)
for x in range(GRID):
    for z in range(GRID):
        Entity(model='plane', position=(x - OFF, 0, z - OFF), scale=1,
               color=color.hex('#232946') if (x + z) % 2 else color.hex('#2b325a'))
wc = color.hex('#4a5578')
Entity(model='cube', position=(0, 0.5, -OFF - 1), scale=(GRID + 2, 1, 0.5), color=wc)
Entity(model='cube', position=(0, 0.5, OFF + 1), scale=(GRID + 2, 1, 0.5), color=wc)
Entity(model='cube', position=(-OFF - 1, 0.5, 0), scale=(0.5, 1, GRID + 2), color=wc)
Entity(model='cube', position=(OFF + 1, 0.5, 0), scale=(0.5, 1, GRID + 2), color=wc)

# ---------- ui ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD to steer  |  ESC to quit',
                 position=(-0.87, -0.45), scale=1.1, color=color.gray)

# ---------- game state ----------
snake = []            # list of entities, head first
cells = []            # list of (x, z), head first
direction = (1, 0)
pending_dir = (1, 0)
food = None
food_cell = None
score = 0
interval = BASE_SPEED
game_over = False
game_over_ui = []

def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.red,
                      position=cell_to_pos(food_cell))
    else:
        food.position = cell_to_pos(food_cell)
        food.enabled = True

def set_direction(d):
    global pending_dir
    if len(cells) < 2:
        pending_dir = d
        return
    cur = (cells[0][0] - cells[1][0], cells[0][1] - cells[1][1])
    if d[0] == -cur[0] and d[1] == -cur[1]:
        return  # no reversing into yourself
    pending_dir = d

def end_game():
    global game_over
    game_over = True
    if food:
        food.enabled = False
    overlay = Entity(parent=camera.ui, model='quad', color=color.black66,
                     position=(0, 0), scale=(2, 2))
    t1 = Text(text='GAME OVER', origin_y=0.5, origin_x=0.5, position=(0, 0.12),
              scale=3, color=color.red, parent=camera.ui)
    t2 = Text(text=f'Score: {score}', origin_y=0.5, origin_x=0.5, position=(0, -0.02),
              scale=2, color=color.white, parent=camera.ui)
    t3 = Text(text='Press R to restart', origin_y=0.5, origin_x=0.5, position=(0, -0.16),
              scale=1.6, color=color.yellow, parent=camera.ui)
    game_over_ui.extend([overlay, t1, t2, t3])

def restart():
    global snake, cells, direction, pending_dir, food, food_cell
    global score, interval, game_over
    for e in snake:
        destroy(e)
    for e in game_over_ui:
        destroy(e)
    if food:
        destroy(food)
    game_over_ui.clear()
    snake.clear()
    cells.clear()
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    interval = BASE_SPEED
    game_over = False
    food = None
    food_cell = None
    score_text.text = 'Score: 0'
    setup_snake()
    spawn_food()
    invoke(step, delay=interval)

def setup_snake():
    start = [(9, 9), (8, 9), (7, 9)]
    for i, c in enumerate(start):
        col = color.green if i == 0 else color.green.dark
        e = Entity(model='cube', scale=0.9, color=col, position=cell_to_pos(c))
        snake.append(e)
        cells.append(c)

def step():
    global cells, direction, pending_dir, score, interval, food_cell
    if game_over:
        return
    direction = pending_dir
    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return
    # self collision (tail cell will move away unless we eat)
    body_to_check = cells if (nx, nz) == food_cell else cells[:-1]
    if (nx, nz) in body_to_check:
        end_game()
        return

    cells.insert(0, (nx, nz))
    head = Entity(model='cube', scale=0.95, color=color.green.lighter,
                  position=cell_to_pos((nx, nz)))
    snake.insert(0, head)

    if (nx, nz) == food_cell:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_SPEED, interval * SPEED_STEP)
        spawn_food()
    else:
        cells.pop()
        tail = snake.pop()
        destroy(tail)

    invoke(step, delay=interval)

def update():
    if food and food.enabled and not game_over:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + sin(time.time() * 4) * 0.12

# ---------- input ----------
@input(key='up arrow')
def k_up(): set_direction((0, 1))

@input(key='down arrow')
def k_down(): set_direction((0, -1))

@input(key='left arrow')
def k_left(): set_direction((-1, 0))

@input(key='right arrow')
def k_right(): set_direction((1, 0))

@input(key='w')
def k_w(): set_direction((0, 1))

@input(key='s')
def k_s(): set_direction((0, -1))

@input(key='a')
def k_a(): set_direction((-1, 0))

@input(key='d')
def k_d(): set_direction((1, 0))

@input(key='escape')
def k_esc():
    application.quit()

@input(key='r')
def k_r():
    if game_over:
        restart()

# ---------- start ----------
setup_snake()
spawn_food()
invoke(step, delay=interval)

app.run()
