from ursina import Ursina, Entity, Text, color, camera, input
import random
import time

app = Ursina()

GRID = 20
HALF = (GRID - 1) / 2

camera.position = (0, 24, -14)
camera.rotation_x = -52
camera.fov = 60

board = Entity(model='cube', scale=(GRID, 0.2, GRID), color=color.rgb(25, 25, 35), position=(0, -0.11, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3, color=color.red, visible=False)

snake = []
snake_entities = []
food_entity = None
food_cell = None
direction = (1, 0)
pending_direction = None
score = 0
game_over = False
move_interval = 0.18
last_move = 0.0


def cell_pos(i, j):
    return (i - HALF, 0.45, j - HALF)


def spawn_food():
    global food_entity, food_cell
    if food_entity is not None:
        food_entity.destroy()
    occupied = set(snake)
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    food_cell = random.choice(free)
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.orange, position=cell_pos(*food_cell))


def sync_entities():
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.green, position=(0, 0.45, 0))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for idx, (e, (i, j)) in enumerate(zip(snake_entities, snake)):
        e.position = cell_pos(i, j)
        e.color = color.lime if idx == 0 else color.green


def update_score_text():
    score_text.text = f'Score: {score}'


def reset():
    global snake, snake_entities, food_entity, food_cell, direction, pending_direction
    global score, game_over, move_interval, last_move
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = None
    score = 0
    game_over = False
    move_interval = 0.18
    last_move = time.time()
    game_over_text.visible = False
    update_score_text()
    sync_entities()
    spawn_food()


def step():
    global score, game_over, move_interval
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID) or new_head in snake:
        game_over = True
        game_over_text.visible = True
        return
    snake.insert(0, new_head)
    if new_head == food_cell:
        score += 1
        move_interval = max(0.06, move_interval - 0.012)
        update_score_text()
        spawn_food()
    else:
        snake.pop()
    sync_entities()


def update():
    global pending_direction, direction, last_move
    if input('r'):
        reset()
        return
    if game_over:
        return
    if input('left') or input('a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif input('right') or input('d'):
        if direction != (-1, 0):
            pending_direction = (1, 0)
    elif input('up') or input('w'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif input('down') or input('s'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    if pending_direction is not None:
        direction = pending_direction
        pending_direction = None
    if time.time() - last_move >= move_interval:
        step()
        last_move = time.time()


reset()
app.run()
