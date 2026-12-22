from ursina import Ursina, Entity, Text, color, camera, destroy
import random

app = Ursina()
window_title = 'Snake'
camera.position = (0, 24, -16)
camera.look_at(0, 0, 0)

GRID = 20
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.07

# Board
Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, position=(0, -0.51, 0))
# Border walls (visual)
Entity(model='cube', scale=(GRID + 0.5, 1, 0.5), color=color.gray, position=(0, 0, -GRID / 2 - 0.25))
Entity(model='cube', scale=(GRID + 0.5, 1, 0.5), color=color.gray, position=(0, 0, GRID / 2 + 0.25))
Entity(model='cube', scale=(0.5, 1, GRID + 0.5), color=color.gray, position=(-GRID / 2 - 0.25, 0, 0))
Entity(model='cube', scale=(0.5, 1, GRID + 0.5), color=color.gray, position=(GRID / 2 + 0.25, 0, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
overlay_text = Text(text='', position=(0, 0.1), scale=3, color=color.red)

food_entity = Entity(model='cube', color=color.red, scale=0.8)

body = []
snake_entities = []
food = (0, 0)
dir = (1, 0)
next_dir = (1, 0)
score = 0
timer = 0.0
state = 'playing'


def cell_to_world(cell):
    return (cell[0] - (GRID - 1) / 2, 0, cell[1] - (GRID - 1) / 2)


def spawn_food():
    global food
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in body]
    food = random.choice(free)
    x, y, z = cell_to_world(food)
    food_entity.position = (x, y, z)


def update_score_text():
    score_text.text = f'Score: {score}'


def add_snake_entity(cell, is_head=False):
    x, y, z = cell_to_world(cell)
    e = Entity(model='cube', color=color.lime if is_head else color.green,
               position=(x, y, z), scale=0.9)
    snake_entities.insert(0, e) if is_head else snake_entities.append(e)
    return e


def refresh_snake_colors():
    for idx, e in enumerate(snake_entities):
        e.color = color.lime if idx == 0 else color.green


def reset():
    global body, snake_entities, dir, next_dir, score, timer, state
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    body = [(9, 9), (8, 9), (7, 9)]
    dir = (1, 0)
    next_dir = (1, 0)
    score = 0
    timer = 0.0
    state = 'playing'
    for i, cell in enumerate(body):
        add_snake_entity(cell, is_head=(i == 0))
    # add_snake_entity inserts at 0 when is_head, so rebuild in order
    snake_entities.reverse()
    refresh_snake_colors()
    spawn_food()
    update_score_text()
    overlay_text.text = ''


def game_over():
    global state
    state = 'over'
    overlay_text.text = 'GAME OVER\nPress R to restart'


def step():
    global dir, next_dir, body, score, food
    if next_dir and not (next_dir[0] == -dir[0] and next_dir[1] == -dir[1]):
        dir = next_dir

    head = body[0]
    new_head = (head[0] + dir[0], head[1] + dir[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return

    will_eat = (new_head == food)

    if will_eat:
        if new_head in set(body):
            game_over()
            return
    else:
        if new_head in set(body[:-1]):
            game_over()
            return

    body.insert(0, new_head)
    add_snake_entity(new_head, is_head=True)

    if will_eat:
        score += 1
        update_score_text()
        spawn_food()
    else:
        body.pop()
        destroy(snake_entities.pop())

    refresh_snake_colors()


def input(key):
    global next_dir
    if key == 'r' or key == 'R':
        reset()
        return
    if state != 'playing':
        return
    if key in ('left', 'a'):
        next_dir = (-1, 0)
    elif key in ('right', 'd'):
        next_dir = (1, 0)
    elif key in ('up', 'w'):
        next_dir = (0, 1)
    elif key in ('down', 's'):
        next_dir = (0, -1)


def update(dt):
    global timer
    if state != 'playing':
        return
    timer += dt
    interval = max(MIN_INTERVAL, BASE_INTERVAL - score * 0.008)
    if timer >= interval:
        timer = 0.0
        step()


reset()
app.run()
