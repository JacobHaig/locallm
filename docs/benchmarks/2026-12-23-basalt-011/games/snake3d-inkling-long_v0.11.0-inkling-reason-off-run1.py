from ursina import *
import random
import math

GRID = 20
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.06

app = Ursina()
camera.position = (0, 26, -18)
camera.look_at(Vec3(0, 0, 0))

board = Entity(model='cube', scale=(GRID, 0.5, GRID), color=color.gray, position=(0, -0.25, 0))
for x, z, sx, sz in [
    (0, -GRID/2 - 0.25, GRID + 1, 0.5),
    (0,  GRID/2 + 0.25, GRID + 1, 0.5),
    (-GRID/2 - 0.25, 0, 0.5, GRID + 1),
    ( GRID/2 + 0.25, 0, 0.5, GRID + 1),
]:
    Entity(model='cube', scale=(sx, 1.0, sz), color=color.white, position=(x, 0.5, z))

score_text = Text(text='Score: 0', position=(-0.85, 0.85), scale=2, color=color.white)
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=4, color=color.red, visible=False)

snake = []
snake_entities = []
food = None
food_cell = None
dir = (1, 0)
score = 0
move_interval = BASE_INTERVAL
timer = 0
elapsed = 0
game_over = False


def cell_pos(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.45, cell[1] - (GRID - 1) / 2)


def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    food_cell = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', color=color.red, scale=(0.7, 0.7, 0.7), position=cell_pos(food_cell))


def reset():
    global snake, snake_entities, food, food_cell, dir, score, move_interval, timer, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food:
        destroy(food)
        food = None
    snake = [(9, 10), (8, 10), (7, 10)]
    dir = (1, 0)
    score = 0
    move_interval = BASE_INTERVAL
    timer = 0
    game_over = False
    for i, cell in enumerate(snake):
        e = Entity(model='cube', color=color.yellow if i == 0 else color.green,
                   scale=(0.9, 0.9, 0.9), position=cell_pos(cell))
        snake_entities.append(e)
    spawn_food()
    score_text.text = 'Score: 0'
    over_text.visible = False


def step():
    global snake, snake_entities, score, move_interval, game_over
    new_head = (snake[0][0] + dir[0], snake[0][1] + dir[1])
    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over = True
        over_text.visible = True
        return
    will_eat = new_head == food_cell
    body = snake if will_eat else snake[:-1]
    if new_head in body:
        game_over = True
        over_text.visible = True
        return
    snake.insert(0, new_head)
    if will_eat:
        score += 1
        move_interval = max(MIN_INTERVAL, BASE_INTERVAL - score * 0.008)
        score_text.text = f'Score: {score}'
        e = Entity(model='cube', color=color.green, scale=(0.9, 0.9, 0.9), position=cell_pos(new_head))
        snake_entities.insert(0, e)
        spawn_food()
    else:
        snake.pop()
        destroy(snake_entities.pop())
    for i, (cell, e) in enumerate(zip(snake, snake_entities)):
        e.position = cell_pos(cell)
        e.color = color.yellow if i == 0 else color.green


def input(key):
    global dir, game_over
    key = key.lower()
    if key == 'r':
        reset()
        return
    if game_over:
        return
    new_dir = None
    if key in ('up', 'w', 'arrow up'):
        new_dir = (0, 1)
    elif key in ('down', 's', 'arrow down'):
        new_dir = (0, -1)
    elif key in ('left', 'a', 'arrow left'):
        new_dir = (-1, 0)
    elif key in ('right', 'd', 'arrow right'):
        new_dir = (1, 0)
    if new_dir and new_dir != (-dir[0], -dir[1]) and new_dir != dir:
        dir = new_dir


def update():
    global timer, elapsed
    elapsed += time.dt
    if food:
        food.rotation_y += time.dt * 3
        food.y = 0.5 + math.sin(elapsed * 5) * 0.12
    if game_over:
        return
    timer += time.dt
    if timer >= move_interval:
        timer = 0
        step()


reset()
app.run()
