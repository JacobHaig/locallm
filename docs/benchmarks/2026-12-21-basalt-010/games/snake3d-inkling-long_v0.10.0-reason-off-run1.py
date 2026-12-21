from ursina import Ursina, Entity, Text, camera, time
import random

app = Ursina()

GRID = 20
CELL = 1.0
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.06

camera.position = (0, 18, -14)
camera.look_at(0, 0, 0)
camera.fov = 60

# Board
board = Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0), color=color_dark := (0.08, 0.10, 0.14))
for i in range(GRID + 1):
    z = i - GRID / 2
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.01, z), color=(0.25, 0.30, 0.38))
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(z, 0.01, 0), color=(0.25, 0.30, 0.38))

score_text = Text(text='Score: 0', position=(-0.45, 0.45), scale=2, origin=(-0.5, 0.5), color=(1, 1, 1))
msg_text = Text(text='', position=(0, 0.1), scale=3, origin=(0, 0.5), color=(1, 0.3, 0.3))

snake_entities = []
food_entity = None
snake = []
food_pos = None
direction = (1, 0)
pending_dir = (1, 0)
score = 0
interval = BASE_INTERVAL
step_timer = 0.0
game_over = False


def cell_to_world(cell):
    return (cell[0] - (GRID - 1) / 2, cell[1] - (GRID - 1) / 2)


def world_to_cell(x, z):
    return (int(round(x + (GRID - 1) / 2)), int(round(z + (GRID - 1) / 2)))


def free_cells():
    occupied = set(snake)
    return [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]


def spawn_food():
    global food_pos, food_entity
    cells = free_cells()
    if not cells:
        return False
    food_pos = random.choice(cells)
    wx, wz = cell_to_world(food_pos)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, 0.45, wz), color=(1, 0.2, 0.2))
    else:
        food_entity.position = (wx, 0.45, wz)
    return True


def make_snake_entities():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for _ in snake:
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=(0.2, 0.9, 0.3))
        snake_entities.append(e)
    update_snake_entities()


def update_snake_entities():
    for idx, cell in enumerate(snake):
        wx, wz = cell_to_world(cell)
        snake_entities[idx].position = (wx, 0.45, wz)
        snake_entities[idx].color = (0.4, 1.0, 0.4) if idx == 0 else (0.2, 0.85, 0.3)


def reset_game():
    global snake, direction, pending_dir, score, interval, step_timer, game_over, food_pos, food_entity
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake = [(5, 10), (4, 10), (3, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    interval = BASE_INTERVAL
    step_timer = 0.0
    game_over = False
    msg_text.text = ''
    score_text.text = 'Score: 0'
    make_snake_entities()
    spawn_food()


def step():
    global snake, direction, score, interval, game_over, food_pos
    if pending_dir != (-direction[0], -direction[1]):
        direction = pending_dir

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        msg_text.text = 'GAME OVER - press R'
        return

    will_eat = (new_head == food_pos)
    occupied = set(snake if will_eat else snake[:-1])
    if new_head in occupied:
        game_over = True
        msg_text.text = 'GAME OVER - press R'
        return

    snake.insert(0, new_head)
    if will_eat:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_INTERVAL, interval - 0.008)
        if not spawn_food():
            game_over = True
            msg_text.text = 'YOU WIN - press R'
            return
    else:
        snake.pop()

    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=(0.2, 0.9, 0.3))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    update_snake_entities()


def input(key):
    global pending_dir, game_over
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        pending_dir = (0, 1)
    elif key in ('down arrow', 's'):
        pending_dir = (0, -1)
    elif key in ('left arrow', 'a'):
        pending_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        pending_dir = (1, 0)


def update():
    global step_timer
    if food_entity is not None:
        s = 0.65 + 0.12 * (1 + (0.5 * (1 + (1 if (time.time * 5) % 2 < 1 else -1)))) * 0.5
        food_entity.scale = (0.65 + 0.1 * (1 if int(time.time * 4) % 2 == 0 else -1),) * 3
        food_entity.rotation_y += time.dt * 3

    if game_over:
        return
    step_timer -= time.dt
    if step_timer <= 0:
        step()
        step_timer = interval


reset_game()
app.run()
