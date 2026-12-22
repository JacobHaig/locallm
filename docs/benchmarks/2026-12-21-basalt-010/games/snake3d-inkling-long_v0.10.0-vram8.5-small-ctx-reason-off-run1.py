from ursina import Ursina, Entity, Text, color, camera
import random

app = Ursina()

GRID = 20
CELL = 1.0
START_INTERVAL = 0.18
MIN_INTERVAL = 0.06

camera.position = (0, 22, -13)
camera.rotation_x = -58
camera.fov = 60

ambient_light = (0.55, 0.55, 0.55)

board = Entity(model='cube', scale=(GRID, 0.2, GRID), color=color.dark_gray, position=(0, -0.1, 0))
border = Entity(model='cube', scale=(GRID + 1.2, 0.6, GRID + 1.2), color=color.gray, position=(0, -0.35, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-1, 0))
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3, color=color.red, origin=(0, 0), visible=False)

snake = []
snake_entities = []
food_cell = None
food_entity = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
timer = 0.0
interval = START_INTERVAL


def cell_to_world(cx, cz):
    return (cx - (GRID - 1) / 2, 0.5, cz - (GRID - 1) / 2)


def free_cells():
    occupied = set(snake)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]


def spawn_food():
    global food_cell, food_entity
    cells = free_cells()
    food_cell = random.choice(cells)
    if food_entity is not None:
        food_entity.destroy()
    wx, wy, wz = cell_to_world(*food_cell)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.red, position=(wx, wy, wz))


def make_snake_entity(is_head):
    return Entity(model='cube', scale=(0.85, 0.85, 0.85), color=color.lime if is_head else color.green, position=(0, 0.5, 0))


def reset_game():
    global snake, snake_entities, food_cell, food_entity, direction, pending_direction
    global score, game_over, timer, interval

    for e in snake_entities:
        e.destroy()
    snake_entities = []
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None

    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    timer = 0.0
    interval = START_INTERVAL
    score_text.text = 'Score: 0'
    over_text.visible = False

    for i, cell in enumerate(snake):
        e = make_snake_entity(i == 0)
        wx, wy, wz = cell_to_world(*cell)
        e.position = (wx, wy, wz)
        snake_entities.append(e)

    spawn_food()


def sync_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = make_snake_entity(False)
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()

    for i, cell in enumerate(snake):
        wx, wy, wz = cell_to_world(*cell)
        snake_entities[i].position = (wx, wy, wz)
        snake_entities[i].color = color.lime if i == 0 else color.green


def step():
    global snake, direction, score, game_over, interval

    direction = pending_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over = True
        over_text.visible = True
        return

    if new_head in snake:
        game_over = True
        over_text.visible = True
        return

    ate = (new_head == food_cell)

    if ate:
        snake = [new_head] + snake
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.008)
        spawn_food()
    else:
        snake = [new_head] + snake[:-1]

    sync_entities()


def input(key):
    global pending_direction, game_over

    if key == 'r':
        reset_game()
        return

    if game_over:
        return

    new_dir = None
    if key in ('left arrow', 'a'):
        new_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        new_dir = (1, 0)
    elif key in ('up arrow', 'w'):
        new_dir = (0, 1)
    elif key in ('down arrow', 's'):
        new_dir = (0, -1)

    if new_dir is None:
        return

    if len(snake) > 1 and new_dir == (-direction[0], -direction[1]):
        return

    pending_direction = new_dir


def update():
    global timer

    if game_over:
        return

    timer += 1 / 60
    if timer >= interval:
        timer = 0.0
        step()


reset_game()
app.run()
