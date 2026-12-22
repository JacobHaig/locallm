import random
from ursina import *

GRID_SIZE = 20

app = Ursina()
window.title = '3D Snake'

camera.position = (0, 28, 16)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

# Board base
Entity(
    model='cube',
    scale=(20, 0.1, 20),
    position=(0, -0.1, 0),
    color=color.dark_gray
)

# Checkerboard tiles
for gx in range(GRID_SIZE):
    for gz in range(GRID_SIZE):
        Entity(
            model='cube',
            scale=(0.98, 0.1, 0.98),
            position=(gx - 9.5, -0.05, gz - 9.5),
            color=color.light_gray if (gx + gz) % 2 == 0 else color.gray
        )

# Walls
Entity(model='cube', scale=(22, 1, 1), position=(0, 0.5, -10.5), color=color.orange)
Entity(model='cube', scale=(22, 1, 1), position=(0, 0.5, 10.5), color=color.orange)
Entity(model='cube', scale=(1, 1, 22), position=(-10.5, 0.5, 0), color=color.orange)
Entity(model='cube', scale=(1, 1, 22), position=(10.5, 0.5, 0), color=color.orange)

# UI
score_text = Text(
    parent=camera.ui,
    text='Score: 0',
    position=(-0.85, 0.45),
    origin_x=-1,
    origin_y=1,
    scale=2,
    color=color.white
)

game_over_text = Text(
    parent=camera.ui,
    text='GAME OVER! Press R to restart',
    position=(0, 0),
    origin_x=0,
    origin_y=0,
    scale=3,
    color=color.red
)
game_over_text.visible = False

Text(
    parent=camera.ui,
    text='Arrow Keys / WASD to move  -  R to restart',
    position=(0, -0.45),
    origin_x=0,
    origin_y=-1,
    scale=1,
    color=color.white
)

# Game state
snake = []
segment_entities = []
food_entity = None
food_pos = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
interval = 0.25
timer = 0.0
game_over = False


def grid_to_world(pos):
    return Vec3(pos[0] - 9.5, 0.5, pos[1] - 9.5)


def spawn_food():
    global food_pos, food_entity
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        set_game_over()
        return
    food_pos = random.choice(free_cells)
    if food_entity is None:
        food_entity = Entity(
            model='cube',
            color=color.red,
            scale=0.7,
            position=grid_to_world(food_pos)
        )
    else:
        food_entity.position = grid_to_world(food_pos)
        food_entity.rotation = Vec3(0, 0, 0)
        food_entity.visible = True


def sync_snake_visuals():
    while len(segment_entities) < len(snake):
        segment_entities.append(Entity(
            model='cube',
            color=color.green,
            scale=0.9,
            position=grid_to_world(snake[-1])
        ))
    for i, entity in enumerate(segment_entities):
        entity.position = grid_to_world(snake[i])
        entity.color = color.lime if i == 0 else color.green


def set_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True
    if segment_entities:
        segment_entities[0].color = color.red


def step():
    global direction, score, interval

    direction = next_direction
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return

    eating = (new_head == food_pos)

    # Self collision (tail vacates when not eating)
    body = snake if eating else snake[:-1]
    if new_head in body:
        set_game_over()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(0.08, interval - 0.008)
        spawn_food()
    else:
        snake.pop()

    sync_snake_visuals()


def reset_game():
    global snake, direction, next_direction, score, interval, timer, game_over

    for entity in segment_entities:
        entity.destroy()
    segment_entities.clear()

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    interval = 0.25
    timer = 0.0
    game_over = False

    score_text.text = f'Score: {score}'
    game_over_text.visible = False

    sync_snake_visuals()
    spawn_food()


def input(key):
    global next_direction, game_over

    if key == 'r':
        reset_game()
        return

    if game_over:
        return

    directions = {
        'up': (0, -1),
        'w': (0, -1),
        'down': (0, 1),
        's': (0, 1),
        'left': (-1, 0),
        'a': (-1, 0),
        'right': (1, 0),
        'd': (1, 0),
    }

    if key in directions:
        candidate = directions[key]
        if candidate != next_direction and candidate != (-next_direction[0], -next_direction[1]):
            next_direction = candidate


def update():
    global timer

    if food_entity is not None:
        food_entity.rotation_y += time.dt * 120

    if game_over:
        return

    timer += time.dt
    if timer >= interval:
        timer = 0
        step()


reset_game()
app.run()
