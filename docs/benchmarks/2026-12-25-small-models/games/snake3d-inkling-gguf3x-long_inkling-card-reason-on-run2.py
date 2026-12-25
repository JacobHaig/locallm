from ursina import *
from random import choice
import math

GRID = 20
BASE_STEP = 0.22
MIN_STEP = 0.06
SPEED_STEP = 0.008

HEAD_COLOR = color.rgb(130, 235, 130)
BODY_COLOR = color.rgb(55, 175, 85)
FOOD_COLOR = color.rgb(245, 95, 95)
WALL_COLOR = color.rgb(72, 84, 118)
GRID_COLOR = color.rgb(46, 54, 74)
FLOOR_COLOR = color.rgb(28, 33, 46)

app = Ursina()

window.title = 'Snake'
window.color = color.rgb(14, 16, 23)

camera.fov = 55
camera.position = (0, 16, -13)
camera.rotation_x = 51

DirectionalLight(rotation=(50, -30, 0))

floor = Entity(model='plane', scale=(GRID, 1, GRID), color=FLOOR_COLOR)

for i in range(GRID + 1):
    p = i - GRID / 2
    Line(start=(p, 0.02, -GRID / 2), end=(p, 0.02, GRID / 2), color=GRID_COLOR)
    Line(start=(-GRID / 2, 0.02, p), end=(GRID / 2, 0.02, p), color=GRID_COLOR)

WALL_H = 0.8
for pos, scale in (
    ((0, WALL_H / 2, GRID / 2 + 0.3), (GRID + 1.4, WALL_H, 0.6)),
    ((0, WALL_H / 2, -GRID / 2 - 0.3), (GRID + 1.4, WALL_H, 0.6)),
    ((GRID / 2 + 0.3, WALL_H / 2, 0), (0.6, WALL_H, GRID + 1.4)),
    ((-GRID / 2 - 0.3, WALL_H / 2, 0), (0.6, WALL_H, GRID + 1.4)),
):
    Entity(model='cube', position=pos, scale=scale, color=WALL_COLOR)

score_text = Text(parent=camera.ui, text='Score: 0', position=(-0.82, 0.42),
                 scale=2, color=color.rgb(235, 238, 248), anchor_x='left')
hint_text = Text(parent=camera.ui, text='Arrows / WASD to steer    •    R to restart',
                 position=(0, -0.44), scale=1.1, color=color.rgb(150, 158, 180))
game_over_text = Text(parent=camera.ui, text='GAME OVER  —  Press R to restart',
                      position=(0, 0.05), scale=3.5, color=color.rgb(255, 115, 115))
game_over_text.enabled = False

snake = []
snake_ents = []
food_cell = None
direction = (1, 0)
pending_dir = None
score = 0
step_time = BASE_STEP
timer = 0.0
game_over = False

food = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=FOOD_COLOR)


def cell_pos(cell):
    x, z = cell
    return Vec3(x - GRID / 2 + 0.5, 0.35, z - GRID / 2 + 0.5)


def spawn_food():
    global food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        food_cell = None
        food.enabled = False
        return
    food_cell = choice(free)
    food.enabled = True
    food.position = (food_cell[0] - GRID / 2 + 0.5, 0.4, food_cell[1] - GRID / 2 + 0.5)


def update_score():
    score_text.text = f'Score: {score}'


def reset():
    global snake, snake_ents, direction, pending_dir, score, step_time, timer, game_over
    for e in snake_ents:
        destroy(e)
    snake_ents = []
    direction = (1, 0)
    pending_dir = None
    score = 0
    step_time = BASE_STEP
    timer = 0.0
    game_over = False
    start = (GRID // 2, GRID // 2)
    snake = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
    for i, c in enumerate(snake):
        e = Entity(model='cube', scale=(0.85, 0.55, 0.85), position=cell_pos(c),
                   color=HEAD_COLOR if i == 0 else BODY_COLOR)
        snake_ents.append(e)
    update_score()
    spawn_food()
    game_over_text.enabled = False


def set_game_over(win=False):
    global game_over
    game_over = True
    game_over_text.text = 'YOU WIN — Press R to restart' if win else 'GAME OVER — Press R to restart'
    game_over_text.color = color.rgb(120, 240, 140) if win else color.rgb(255, 115, 115)
    game_over_text.enabled = True


def step():
    global direction, pending_dir, snake, snake_ents, score, step_time
    if pending_dir is not None:
        if not (pending_dir[0] == -direction[0] and pending_dir[1] == -direction[1]):
            direction = pending_dir
        pending_dir = None
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        set_game_over()
        return
    eating = (new_head == food_cell)
    check_cells = snake if eating else snake[:-1]
    if new_head in set(check_cells):
        set_game_over()
        return
    head_ent = Entity(model='cube', scale=(0.85, 0.55, 0.85),
                      position=cell_pos(new_head), color=HEAD_COLOR)
    snake.insert(0, new_head)
    snake_ents.insert(0, head_ent)
    if eating:
        score += 1
        update_score()
        step_time = max(MIN_STEP, BASE_STEP - score * SPEED_STEP)
        spawn_food()
        if food_cell is None:
            set_game_over(win=True)
    else:
        snake.pop()
        destroy(snake_ents.pop())
    for i, e in enumerate(snake_ents):
        e.color = HEAD_COLOR if i == 0 else BODY_COLOR


def key_pressed(key):
    global pending_dir
    if game_over:
        if key == 'r':
            reset()
        return
    if key in ('left', 'a'):
        pending_dir = (-1, 0)
    elif key in ('right', 'd'):
        pending_dir = (1, 0)
    elif key in ('up', 'w'):
        pending_dir = (0, 1)
    elif key in ('down', 's'):
        pending_dir = (0, -1)
    elif key == 'r':
        reset()


def update():
    global timer
    dt = time.dt
    if not game_over:
        timer -= dt
        if timer <= 0:
            step()
            timer = step_time
    if food.enabled:
        food.rotation_y += dt * 3
        food.y = 0.4 + math.sin(time.time * 4) * 0.12


reset()
app.run()
