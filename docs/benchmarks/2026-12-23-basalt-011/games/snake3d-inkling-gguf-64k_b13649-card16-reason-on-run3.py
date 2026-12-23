from math import atan2, degrees, sin
from random import choice

from ursina import *

app = Ursina()

GRID = 20
START_STEP = 0.20
MIN_STEP = 0.055
STEP_DECAY = 0.0075

# ---------------- camera & world ----------------
camera.position = (0, 23, -17)
camera.rotation_x = 55
camera.fov = 62

board_color = color.rgb(22, 40, 28)
grid_color = color.rgb(34, 58, 40)
wall_color = color.rgb(78, 96, 78)

Entity(model='plane', scale=(GRID + 0.6, 1, GRID + 0.6), color=board_color, y=0)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(GRID, 0.02, 0.035), position=(0, 0.011, p), color=grid_color)
    Entity(model='cube', scale=(0.035, 0.02, GRID), position=(p, 0.011, 0), color=grid_color)

wall_h = 1.0
Entity(model='cube', scale=(GRID + 1.2, wall_h, 0.4), position=(0, wall_h / 2, GRID / 2 + 0.2), color=wall_color)
Entity(model='cube', scale=(GRID + 1.2, wall_h, 0.4), position=(0, wall_h / 2, -GRID / 2 - 0.2), color=wall_color)
Entity(model='cube', scale=(0.4, wall_h, GRID + 1.2), position=(GRID / 2 + 0.2, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.4, wall_h, GRID + 1.2), position=(-GRID / 2 - 0.2, wall_h / 2, 0), color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(0, 0.44), scale=2.2, color=color.white, background=True)
hint_text = Text(text='Arrow keys / WASD: steer      R: restart', position=(0, -0.45), scale=1.3,
                 color=color.rgb(200, 210, 200), background=True)
game_over_text = Text(text='', position=(0, 0.0), scale=3.2, color=color.rgb(255, 90, 90),
                      background=True, visible=False)

# ---------------- game objects ----------------
head_color = color.rgb(140, 245, 110)
body_color = color.rgb(55, 185, 75)

food_entity = Entity(model='cube', scale=0.5, color=color.rgb(255, 70, 70))

snake_entities = []
snake = []
food_cell = None
direction = (0, 1)
pending_direction = (0, 1)
score = 0
step_time = START_STEP
move_timer = 0.0
state = 'playing'


def cell_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.42, cell[1] - GRID / 2 + 0.5)


def make_segment(is_head):
    e = Entity(model='cube', scale=0.86 if is_head else 0.76,
               color=head_color if is_head else body_color)
    if is_head:
        Entity(parent=e, model='cube', scale=0.16, color=color.white, position=(-0.22, 0.18, -0.42))
        Entity(parent=e, model='cube', scale=0.16, color=color.white, position=(0.22, 0.18, -0.42))
    e.target = Vec3(0, 0, 0)
    return e


def spawn_food():
    global food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        food_cell = None
        food_entity.visible = False
        return
    food_cell = choice(free)
    food_entity.visible = True
    food_entity.position = Vec3(food_cell[0] - GRID / 2 + 0.5, 0.55, food_cell[1] - GRID / 2 + 0.5)


def update_score_text():
    score_text.text = f'Score: {score}'


def update_targets():
    for i, cell in enumerate(snake):
        snake_entities[i].target = cell_pos(cell)


def game_over(won=False):
    global state
    state = 'over'
    title = 'YOU WIN!' if won else 'GAME OVER'
    game_over_text.text = f'{title}\nScore: {score}\nPress R to restart'
    game_over_text.color = color.rgb(255, 220, 80) if won else color.rgb(255, 90, 90)
    game_over_text.visible = True


def reset():
    global snake, snake_entities, food_cell, direction, pending_direction
    global score, step_time, move_timer, state

    for e in snake_entities:
        e.destroy()
    snake_entities = []

    snake = [(9, 4), (9, 3), (9, 2)]
    direction = (0, 1)
    pending_direction = (0, 1)
    score = 0
    step_time = START_STEP
    move_timer = 0.0
    state = 'playing'

    for i, cell in enumerate(snake):
        e = make_segment(i == 0)
        e.position = cell_pos(cell)
        e.target = cell_pos(cell)
        snake_entities.append(e)

    snake_entities[0].rotation_y = degrees(atan2(-direction[0], -direction[1]))

    spawn_food()
    update_score_text()
    game_over_text.visible = False


def step():
    global direction, snake, score, step_time, food_cell

    dx, dz = pending_direction
    if (dx, dz) != (-direction[0], -direction[1]):
        direction = (dx, dz)

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over()
        return

    eating = food_cell is not None and (nx, nz) == food_cell
    check_body = snake if eating else snake[:-1]
    if (nx, nz) in set(check_body):
        game_over()
        return

    snake.insert(0, (nx, nz))

    if eating:
        score += 1
        step_time = max(MIN_STEP, START_STEP - score * STEP_DECAY)
        new_e = make_segment(False)
        new_e.position = cell_pos(snake[-1])
        new_e.target = cell_pos(snake[-1])
        snake_entities.append(new_e)
        spawn_food()
        update_targets()
        update_score_text()
        if food_cell is None:
            game_over(won=True)
            return
    else:
        snake.pop()
        update_targets()
        update_score_text()

    head = snake_entities[0]
    head.rotation_y = degrees(atan2(-direction[0], -direction[1]))


def input(key):
    global pending_direction
    mapping = {
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        pending_direction = mapping[key]
    elif key == 'r':
        reset()


def update():
    global move_timer

    if state == 'playing':
        move_timer += time.dt
        if move_timer >= step_time:
            move_timer = 0.0
            step()

    t = min(1.0, time.dt * 16)
    for e in snake_entities:
        e.position = lerp(e.position, e.target, t)

    if food_cell is not None and food_entity.visible:
        food_entity.rotation_y += time.dt * 160
        food_entity.y = 0.55 + sin(time.time * 4.5) * 0.12


reset()
app.run()
