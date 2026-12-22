import math
import random

from ursina import *

N = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.06
SPEED_PER_FOOD = 0.012

app = Ursina()

camera.position = (0, 20, -16)
camera.look_at(Vec3(0, 0, 0))

board = Entity(model='cube', color=color.black, scale=(N + 0.4, 0.3, N + 0.4), position=(0, -0.15, 0))
for k in range(N + 1):
    pos = k - N / 2
    Entity(model='cube', color=color.gray, scale=(0.04, 0.02, N), position=(pos, 0.01, 0))
    Entity(model='cube', color=color.gray, scale=(N, 0.02, 0.04), position=(0, 0.01, pos))

food = Entity(model='cube', color=color.red, scale=(0.6, 0.6, 0.6), position=(0, 0.5, 0))
score_text = Text(text='Score: 0', origin=(-1, 1), position=(-0.92, 0.92), scale=2, color=color.white)
overlay_text = Text(text='GAME OVER - Press R', position=(0, 0), origin=(0, 0), scale=3, color=color.white, visible=False)

snake_entities = []
snake = []
direction = (1, 0)
next_dir = (1, 0)
score = 0
food_cell = None
game_over = False
step_timer = 0.0
interval = START_INTERVAL


def cell_to_world(i, j):
    return (i - (N - 1) / 2.0, j - (N - 1) / 2.0)


def spawn_food():
    global food_cell, game_over
    snake_set = set(snake)
    free = [(i, j) for i in range(N) for j in range(N) if (i, j) not in snake_set]
    if not free:
        food_cell = None
        food.visible = False
        game_over = True
        overlay_text.text = 'BOARD FULL - Press R'
        overlay_text.visible = True
        return
    food_cell = random.choice(free)
    x, z = cell_to_world(*food_cell)
    food.position = (x, 0.5, z)
    food.visible = True


def sync_snake_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', color=color.green, scale=(0.85, 0.5, 0.85), position=(0, 0.25, 0))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for idx, (i, j) in enumerate(snake):
        x, z = cell_to_world(i, j)
        e = snake_entities[idx]
        e.position = (x, 0.25, z)
        if idx == 0:
            e.scale = (0.95, 0.55, 0.95)
            e.color = color.yellow
        else:
            e.scale = (0.85, 0.5, 0.85)
            e.color = color.green


def update_score_text():
    score_text.text = 'Score: ' + str(score)


def set_game_over(msg):
    global game_over
    game_over = True
    overlay_text.text = msg
    overlay_text.visible = True


def reset():
    global snake, direction, next_dir, score, game_over, step_timer, interval
    for e in snake_entities:
        e.destroy()
    snake_entities.clear()
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    next_dir = (1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    interval = START_INTERVAL
    overlay_text.visible = False
    spawn_food()
    sync_snake_entities()
    update_score_text()


def step():
    global direction, score, game_over, interval
    direction = next_dir
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= N or new_head[1] < 0 or new_head[1] >= N:
        set_game_over('GAME OVER - Press R')
        return

    will_eat = food_cell is not None and new_head == food_cell
    if will_eat:
        body = set(snake[1:])
    else:
        body = set(snake[1:-1]) if len(snake) > 2 else set()

    if new_head in body:
        set_game_over('GAME OVER - Press R')
        return

    snake.insert(0, new_head)

    if will_eat:
        score += 1
        interval = max(MIN_INTERVAL, START_INTERVAL - score * SPEED_PER_FOOD)
        spawn_food()
    else:
        snake.pop()

    sync_snake_entities()
    update_score_text()


def input(key):
    global next_dir
    k = key.lower()
    d = None
    if k in ('arrowleft', 'left arrow', 'left', 'a'):
        d = (-1, 0)
    elif k in ('arrowright', 'right arrow', 'right', 'd'):
        d = (1, 0)
    elif k in ('arrowup', 'up arrow', 'up', 'w'):
        d = (0, 1)
    elif k in ('arrowdown', 'down arrow', 'down', 's'):
        d = (0, -1)

    if d is not None:
        if (d[0], d[1]) != (-direction[0], -direction[1]):
            next_dir = d
        return

    if k == 'r':
        reset()


def update():
    global step_timer
    food.rotation_y += time.dt * 3
    food.position = (food.position[0], 0.45 + math.sin(time.time * 4) * 0.12, food.position[2])
    if game_over:
        return
    step_timer += time.dt
    while step_timer >= interval and not game_over:
        step_timer -= interval
        step()


reset()
app.run()
