import math
import random
import time

from ursina import Ursina, Entity, Text, color, camera, destroy

app = Ursina()

GRID = 20
HALF = GRID / 2

board = Entity(model='plane', scale=(GRID, GRID), color=color.dark_gray, position=(0, 0, 0))
for x, z, sx, sz in [
    (0, -HALF - 0.2, GRID + 0.8, 0.4),
    (0, HALF + 0.2, GRID + 0.8, 0.4),
    (-HALF - 0.2, 0, 0.4, GRID + 0.8),
    (HALF + 0.2, 0, 0.4, GRID + 0.8),
]:
    Entity(model='cube', scale=(sx, 0.6, sz), color=color.gray, position=(x, 0.2, z))

camera.position = (0, 22, -13)
camera.look_at(0, 0, 0)

score_text = Text(text='Score: 0', parent=camera.ui, position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER - Press R to restart', parent=camera.ui, position=(0, 0), scale=3, color=color.red, visible=False)

snake = []
snake_entities = []
food = None
food_pos = None
direction = (1, 0)
score = 0
game_over = False
last_step = time.time()


def cell_to_world(x, z):
    return (x - HALF + 0.5, 0.45, z - HALF + 0.5)


def update_score_text():
    score_text.text = f'Score: {score}'


def interval():
    return max(0.07, 0.20 - score * 0.008)


def spawn_food():
    global food, food_pos
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        return False
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', color=color.red, scale=0.8)
    food.position = cell_to_world(*food_pos)
    food.visible = True
    return True


def reset():
    global snake, snake_entities, food, food_pos, direction, score, game_over, last_step
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food is not None:
        destroy(food)
        food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    score = 0
    game_over = False
    last_step = time.time()
    for i, (x, z) in enumerate(snake):
        e = Entity(model='cube', color=color.lime if i == 0 else color.green, scale=0.9, position=cell_to_world(x, z))
        snake_entities.append(e)
    spawn_food()
    update_score_text()
    game_over_text.visible = False


def step():
    global snake, score, game_over
    nx = snake[0][0] + direction[0]
    nz = snake[0][1] + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in set(snake):
        game_over = True
        game_over_text.visible = True
        return

    snake.insert(0, (nx, nz))

    if food_pos is not None and (nx, nz) == food_pos:
        score += 1
        update_score_text()
        e = Entity(model='cube', color=color.green, scale=0.9, position=cell_to_world(*snake[-1]))
        snake_entities.append(e)
        if not spawn_food():
            game_over = True
            game_over_text.visible = True
    else:
        snake.pop()
        e = snake_entities.pop()
        destroy(e)

    for i, (x, z) in enumerate(snake):
        snake_entities[i].position = cell_to_world(x, z)


def input(key):
    global direction
    if key == 'r' or key == 'R':
        reset()
        return
    if game_over:
        return
    new = None
    if key in ('up arrow', 'w'):
        new = (0, 1)
    elif key in ('down arrow', 's'):
        new = (0, -1)
    elif key in ('left arrow', 'a'):
        new = (-1, 0)
    elif key in ('right arrow', 'd'):
        new = (1, 0)
    if new is None:
        return
    if new == direction:
        return
    if (new[0], new[1]) == (-direction[0], -direction[1]):
        return
    direction = new


def update():
    global last_step
    if food is not None:
        food.rotation_y += 0.08
        food.y = 0.45 + math.sin(time.time() * 4) * 0.12
    if game_over:
        return
    now = time.time()
    if now - last_step >= interval():
        step()
        last_step = now


reset()
app.run()
