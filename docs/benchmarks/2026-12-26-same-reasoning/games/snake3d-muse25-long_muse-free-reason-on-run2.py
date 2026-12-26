from ursina import *
import random

GRID_SIZE = 20
OFFSET = -GRID_SIZE / 2 + 0.5

app = Ursina(title='3D Snake')

camera.position = (0, 22, 14)
camera.rotation = (55, 0, 0)
camera.fov = 55

DirectionalLight(rotation=(45, -45, 0))

# Board base
Entity(
    model='cube',
    scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(0, -0.51, 0),
    color=color.rgba(0.1, 0.1, 0.12, 1),
)

# Checkerboard tiles
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        is_light = (x + y) % 2 == 0
        Entity(
            model='cube',
            scale=(1, 0.2, 1),
            position=(x + OFFSET, 0, y + OFFSET),
            color=color.rgba(0.35, 0.5, 0.35, 1) if is_light else color.rgba(0.2, 0.35, 0.2, 1),
        )

# Walls
wall_color = color.rgba(0.6, 0.1, 0.1, 1)
Entity(model='cube', scale=(GRID_SIZE + 2, 2, 1), position=(0, 1, -GRID_SIZE / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 2, 2, 1), position=(0, 1, GRID_SIZE / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 2, GRID_SIZE + 2), position=(-GRID_SIZE / 2 - 0.5, 1, 0), color=wall_color)
Entity(model='cube', scale=(1, 2, GRID_SIZE + 2), position=(GRID_SIZE / 2 + 0.5, 1, 0), color=wall_color)

# UI
score_text = Text(
    text='Score: 0',
    parent=camera.ui,
    origin=(-0.5, 0.5),
    position=(-0.88, 0.92),
    scale=2,
    color=color.white,
)
title_text = Text(
    text='SNAKE',
    parent=camera.ui,
    origin=(0.5, 0.5),
    position=(0.88, 0.92),
    scale=2,
    color=color.white,
)
controls_text = Text(
    text='Arrow Keys / WASD: Move    R: Restart',
    parent=camera.ui,
    origin=(0, -0.5),
    position=(0, -0.93),
    scale=1.2,
    color=color.white,
)
game_over_text = Text(
    text='GAME OVER\nPress R to Restart',
    parent=camera.ui,
    origin=(0, 0),
    position=(0, 0.05),
    scale=3.5,
    color=color.rgba(1, 0.2, 0.2, 1),
)
game_over_text.visible = False

# Game state
snake = []
snake_entities = []
food = None
food_entity = None
direction = (1, 0)
pending_direction = None
score = 0
move_interval = 0.16
move_timer = 0.0
game_over = False


def grid_to_world(pos):
    return (pos[0] + OFFSET, 0.6, pos[1] + OFFSET)


def make_snake_segment(is_head=False):
    return Entity(
        model='cube',
        scale=0.9,
        color=color.rgba(1.0, 0.85, 0.1, 1.0) if is_head else color.rgba(0.2, 0.75, 0.2, 1.0),
    )


def update_snake_visuals():
    for i, pos in enumerate(snake):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(pos)


def spawn_food():
    global food, food_entity
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    free_cells = [
        (x, y)
        for x in range(GRID_SIZE)
        for y in range(GRID_SIZE)
        if (x, y) not in snake
    ]
    if not free_cells:
        food = None
        return
    food = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        scale=0.7,
        position=grid_to_world(food),
        color=color.rgba(1.0, 0.15, 0.15, 1.0),
    )


def set_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True


def reset_game():
    global snake, snake_entities, direction, pending_direction, score, move_interval, move_timer, game_over, food, food_entity
    for ent in snake_entities:
        ent.destroy()
    snake_entities = []
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = None
    score = 0
    move_interval = 0.16
    move_timer = 0.0
    game_over = False
    score_text.text = f'Score: {score}'
    game_over_text.visible = False
    for i in range(len(snake)):
        snake_entities.append(make_snake_segment(is_head=(i == 0)))
    update_snake_visuals()
    spawn_food()


def try_set_direction(new_dir):
    global pending_direction
    if game_over:
        return
    if new_dir == (-direction[0], -direction[1]):
        return
    if new_dir == direction:
        return
    pending_direction = new_dir


def move_snake():
    global direction, pending_direction, score, move_interval
    if pending_direction is not None:
        direction = pending_direction
        pending_direction = None

    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return

    eating = (new_head == food)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return

    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.06, move_interval - 0.005)
        snake_entities.append(make_snake_segment(is_head=False))
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()


def update():
    global move_timer
    if game_over:
        if pressed_keys['r']:
            reset_game()
        return

    if pressed_keys['up'] or pressed_keys['w']:
        try_set_direction((0, -1))
    elif pressed_keys['down'] or pressed_keys['s']:
        try_set_direction((0, 1))
    elif pressed_keys['left'] or pressed_keys['a']:
        try_set_direction((-1, 0))
    elif pressed_keys['right'] or pressed_keys['d']:
        try_set_direction((1, 0))

    if food_entity is not None:
        food_entity.rotation.y += 3

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        move_snake()


reset_game()
app.run()
