import math
import random
import time

from ursina import Ursina, Entity, Text, color, camera, destroy

app = Ursina()

GRID = 20
CELL = 1.0
START_SPEED = 0.18
MIN_SPEED = 0.06
SPEED_STEP = 0.012

board = Entity(model='cube', scale=(GRID, 0.5, GRID), color=color.dark_gray, position=(0, -0.25, 0))
# border
Entity(model='cube', scale=(GRID + 0.6, 0.7, 0.4), color=color.orange, position=(0, 0.2, -GRID / 2 - 0.2))
Entity(model='cube', scale=(GRID + 0.6, 0.7, 0.4), color=color.orange, position=(0, 0.2, GRID / 2 + 0.2))
Entity(model='cube', scale=(0.4, 0.7, GRID + 0.6), color=color.orange, position=(-GRID / 2 - 0.2, 0.2, 0))
Entity(model='cube', scale=(0.4, 0.7, GRID + 0.6), color=color.orange, position=(GRID / 2 + 0.2, 0.2, 0))

camera.position = (0, 24, -18)
camera.rotation_x = -55

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(0, 0))
hint_text = Text(text='Arrows / WASD: steer   R: restart', position=(0, -0.45), scale=1.4, color=color.light_gray, origin=(0, 0))

snake = []
snake_entities = []
food_entity = None
food_pos = None
overlay_text = None

score = 0
speed = START_SPEED
step_timer = 0.0
last_step = time.time()
game_over = False
current_dir = (1, 0)
next_dir = (1, 0)


def cell_to_world(x, z):
    return (x - (GRID - 1) / 2, z - (GRID - 1) / 2)


def spawn_food():
    global food_pos, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        food_pos = None
        return
    food_pos = random.choice(free)
    if food_entity is not None:
        destroy(food_entity)
    wx, wz = cell_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(model='cube', color=color.red, scale=0.7, position=(wx, 0.4, wz))


def sync_entities():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, (x, z) in enumerate(snake):
        wx, wz = cell_to_world(x, z)
        e = Entity(
            model='cube',
            color=color.lime if i == 0 else color.green,
            scale=0.85,
            position=(wx, 0.45, wz)
        )
        snake_entities.append(e)


def update_score_text():
    score_text.text = f'Score: {score}'


def show_overlay():
    global overlay_text
    if overlay_text is not None:
        destroy(overlay_text)
    overlay_text = Text(
        text='GAME OVER\nPress R to restart',
        position=(0, 0),
        scale=4,
        color=color.red,
        origin=(0, 0)
    )


def hide_overlay():
    global overlay_text
    if overlay_text is not None:
        destroy(overlay_text)
        overlay_text = None


def game_over_now():
    global game_over
    game_over = True
    show_overlay()


def restart():
    global snake, score, speed, step_timer, last_step, game_over
    global current_dir, next_dir, food_pos, food_entity
    hide_overlay()
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    current_dir = (1, 0)
    next_dir = (1, 0)
    score = 0
    speed = START_SPEED
    step_timer = 0.0
    last_step = time.time()
    game_over = False
    spawn_food()
    sync_entities()
    update_score_text()


def set_dir(dx, dz):
    global next_dir
    if (dx, dz) == (-current_dir[0], -current_dir[1]):
        return
    next_dir = (dx, dz)


def step():
    global current_dir, score, speed, food_pos
    current_dir = next_dir
    dx, dz = current_dir
    nx = snake[0][0] + dx
    nz = snake[0][1] + dz

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over_now()
        return
    if (nx, nz) in snake:
        game_over_now()
        return

    snake.insert(0, (nx, nz))

    if food_pos is not None and (nx, nz) == food_pos:
        score += 1
        speed = max(MIN_SPEED, speed - SPEED_STEP)
        update_score_text()
        spawn_food()
    else:
        snake.pop()

    sync_entities()


def input(key):
    global game_over
    if key == 'r':
        restart()
        return
    if game_over:
        return
    if key in ('up', 'w'):
        set_dir(0, 1)
    elif key in ('down', 's'):
        set_dir(0, -1)
    elif key in ('left', 'a'):
        set_dir(-1, 0)
    elif key in ('right', 'd'):
        set_dir(1, 0)


def update():
    global last_step
    if food_entity is not None:
        s = 0.65 + 0.12 * math.sin(time.time() * 6)
        food_entity.scale = (s, s, s)
    if game_over:
        return
    now = time.time()
    if now - last_step >= speed:
        last_step = now
        step()


restart()
app.run()
