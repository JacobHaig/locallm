import math
import random

from ursina import Ursina, Entity, Text, color, time, destroy, camera

GRID = 20

app = Ursina()

camera.position = (0, 24, 16)
camera.rotation_x = -math.degrees(math.atan2(24, 16))

board = Entity(
    model='cube',
    color=color.black,
    scale=(GRID, 0.5, GRID),
    position=(0, -0.26, 0),
)

for k in range(GRID + 1):
    p = k - GRID / 2
    Entity(model='cube', color=color.white, alpha=0.10, scale=(0.04, 0.02, GRID), position=(p, 0.01, 0))
    Entity(model='cube', color=color.white, alpha=0.10, scale=(GRID, 0.02, 0.04), position=(0, 0.01, p))

score_text = Text(
    text='Score: 0',
    position=(-0.95, 0.45),
    origin=(-1, 0),
    scale=2,
    color=color.white,
)

game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0),
    origin=(0, 0),
    scale=3,
    color=color.red,
    visible=False,
)

body = []
snake_entities = []
dir = (1, 0)
next_dir = (1, 0)
food_pos = (0, 0)
food_entity = None
score = 0
state = 'playing'
step_timer = 0.0


def world_pos(cell, y=0.35):
    return (cell[0] - GRID / 2 + 0.5, y, cell[1] - GRID / 2 + 0.5)


def spawn_food():
    global food_pos, food_entity
    if food_entity is not None:
        destroy(food_entity)
    snake_set = set(body)
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in snake_set]
    food_pos = random.choice(free)
    food_entity = Entity(
        model='cube',
        color=color.red,
        scale=(0.75, 0.75, 0.75),
        position=world_pos(food_pos, 0.4),
    )


def sync_entities():
    global snake_entities
    for i, cell in enumerate(body):
        p = world_pos(cell)
        if i < len(snake_entities):
            e = snake_entities[i]
        else:
            e = Entity(model='cube', scale=(0.9, 0.7, 0.9))
            snake_entities.append(e)
        e.position = p
        e.color = color.yellow if i == 0 else color.green


def game_over():
    global state
    state = 'gameover'
    game_over_text.visible = True


def move_snake():
    global body, score, state

    new_head = (body[0][0] + dir[0], body[0][1] + dir[1])
    eating = new_head == food_pos

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return

    # When not eating, the tail cell will be vacated this step.
    body_check = set(body) if eating else set(body[:-1])
    if new_head in body_check:
        game_over()
        return

    if eating:
        body = [new_head] + body
        score += 1
        score_text.text = 'Score: {}'.format(score)
        spawn_food()
    else:
        body = [new_head] + body[:-1]

    sync_entities()


def reset():
    global body, snake_entities, dir, next_dir, food_pos, food_entity, score, state, step_timer

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    body = [(10, 10), (9, 10), (8, 10), (7, 10)]
    dir = (1, 0)
    next_dir = (1, 0)
    score = 0
    state = 'playing'
    step_timer = 0.0

    game_over_text.visible = False
    score_text.text = 'Score: 0'

    spawn_food()
    sync_entities()


def input(key):
    global next_dir, state

    if key == 'r':
        reset()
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

    if new is None:
        return
    if new == next_dir:
        return
    if new == (-next_dir[0], -next_dir[1]):
        return

    next_dir = new


def update():
    global dir, step_timer

    if state == 'playing':
        dir = next_dir
        step_timer += time.dt
        interval = max(0.07, 0.22 * (0.97 ** score))
        if step_timer >= interval:
            step_timer = 0.0
            move_snake()

    if food_entity is not None:
        food_entity.rotation_y += time.dt * 2.0


reset()
app.run()
