from ursina import *
import math
import random

GRID = 20
CELL_OFFSET = (GRID - 1) / 2
SPEED_START = 0.16
SPEED_MIN = 0.05
SPEED_STEP = 0.006

app = Ursina(title='Snake')

# Camera looking down at an angle
camera.position = (0, 22, 15)
camera.rotation_x = -52

# Board plane + grid lines
Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, position=(0, -0.02, 0))
for i in range(GRID + 1):
    x = i - GRID / 2
    line(start=(x, 0.0, -GRID / 2), end=(x, 0.0, GRID / 2), color=color.gray)
    line(start=(-GRID / 2, 0.0, x), end=(GRID / 2, 0.0, x), color=color.gray)

# Border walls
wall_h = 0.5
Entity(model='cube', scale=(GRID + 0.4, wall_h, 0.4), color=color.light_gray, position=(0, wall_h / 2, -GRID / 2 - 0.2))
Entity(model='cube', scale=(GRID + 0.4, wall_h, 0.4), color=color.light_gray, position=(0, wall_h / 2, GRID / 2 + 0.2))
Entity(model='cube', scale=(0.4, wall_h, GRID + 0.4), color=color.light_gray, position=(-GRID / 2 - 0.2, wall_h / 2, 0))
Entity(model='cube', scale=(0.4, wall_h, GRID + 0.4), color=color.light_gray, position=(GRID / 2 + 0.2, wall_h / 2, 0))

# UI
score_text = Text(text='Score: 0', position=(0, 0.44), scale=1.6, color=color.white)
game_over_text = Text(text='GAME OVER  -  Press R to restart', position=(0, -0.1), scale=2.2, color=color.red, visible=False)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart', position=(0, -0.44), scale=1.1, color=color.gray)

# Food
food = Entity(model='cube', color=color.red, scale=0.62, position=(0, 0.5, 0))

snake_cells = []
snake_entities = []
direction = (0, -1)
pending_dir = None
score = 0
state = 'playing'
step_time = SPEED_START
step_timer = SPEED_START
food_cell = (0, 0)


def cell_world(col, row):
    return Vec3(col - CELL_OFFSET, 0.46, row - CELL_OFFSET)


def update_score_text():
    score_text.text = 'Score: ' + str(score)


def spawn_food():
    global food_cell
    occupied = set(snake_cells)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    if not free:
        return
    food_cell = random.choice(free)
    food.position = cell_world(*food_cell)


def game_over():
    global state, pending_dir
    state = 'over'
    pending_dir = None
    game_over_text.visible = True
    for e in snake_entities:
        e.color = color.red


def restart():
    global direction, pending_dir, score, step_time, step_timer, state, food_cell, snake_cells, snake_entities
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake_cells = [(10, 9), (10, 10), (10, 11)]
    direction = (0, -1)
    pending_dir = None
    score = 0
    step_time = SPEED_START
    step_timer = SPEED_START
    for i, cell in enumerate(snake_cells):
        e = Entity(model='cube', scale=(0.92, 0.92, 0.92), position=cell_world(*cell),
                   color=color.lime if i == 0 else color.green)
        e.target = cell_world(*cell)
        snake_entities.append(e)
    game_over_text.visible = False
    update_score_text()
    spawn_food()
    state = 'playing'


def do_step():
    global direction, pending_dir, score, step_time, food_cell, state

    if pending_dir is not None:
        if pending_dir != direction and not (pending_dir[0] == -direction[0] and pending_dir[1] == -direction[1]):
            direction = pending_dir
        pending_dir = None

    new_head = (snake_cells[0][0] + direction[0], snake_cells[0][1] + direction[1])

    # Wall collision
    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        return game_over()

    eat = (new_head == food_cell)

    # Self collision (tail cell will be vacated unless eating)
    occupied = set(snake_cells if eat else snake_cells[:-1])
    if new_head in occupied:
        return game_over()

    # Shift snake
    snake_cells.insert(0, new_head)
    old_head_pos = cell_world(*snake_cells[1])
    new_head_entity = Entity(model='cube', scale=(1.0, 1.0, 1.0), color=color.lime, position=old_head_pos)
    new_head_entity.target = cell_world(*new_head)
    snake_entities.insert(0, new_head_entity)

    if eat:
        score += 1
        step_time = max(SPEED_MIN, SPEED_START - score * SPEED_STEP)
        update_score_text()
        spawn_food()
    else:
        snake_cells.pop()
        removed = snake_entities.pop()
        removed.destroy()

    # Retarget and recolor all segments
    n = len(snake_cells)
    for i, e in enumerate(snake_entities):
        e.target = cell_world(*snake_cells[i])
        e.color = color.lime if i == 0 else color.green
        e.scale = (1.0, 1.0, 1.0) if i == 0 else (0.88, 0.88, 0.88)


def key_pressed(key):
    if key == 'r':
        restart()
        return
    if state != 'playing':
        return
    new = None
    if key in ('up', 'w'):
        new = (0, -1)
    elif key in ('down', 's'):
        new = (0, 1)
    elif key in ('left', 'a'):
        new = (-1, 0)
    elif key in ('right', 'd'):
        new = (1, 0)
    if new is not None:
        pending_dir = new


def update():
    global step_timer

    dt = time.dt

    if state == 'playing':
        step_timer -= dt
        if step_timer <= 0:
            step_timer = step_time
            do_step()

    # Smooth interpolation toward targets
    k = min(1.0, dt * 14)
    for e in snake_entities:
        e.position = lerp(e.position, e.target, k)

    # Food animation
    food.rotation_y += dt * 3
    food.y = 0.5 + math.sin(time.time * 4) * 0.12
    pulse = 0.62 + 0.08 * math.sin(time.time * 5)
    food.scale = (pulse, pulse, pulse)


restart()
app.run()
