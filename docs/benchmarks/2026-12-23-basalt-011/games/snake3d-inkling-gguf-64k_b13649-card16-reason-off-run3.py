from ursina import Ursina, Entity, Text, color, camera, time
import random

app = Ursina()

GRID = 20
CELL = 1.0
HALF = GRID / 2.0

camera.position = (0, 20, 14)
camera.rotation_x = -50

# Board
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, position=(0, -0.5, 0))
for i in range(GRID + 1):
    z = i - HALF
    Entity(model='cube', scale=(GRID, 0.05, 0.05), color=color.gray, position=(0, -0.45, z))
    Entity(model='cube', scale=(0.05, 0.05, GRID), color=color.gray, position=(i - HALF, -0.45, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3, color=color.red, visible=False)

food = Entity(model='cube', color=color.red, emissive=color.red, scale=(0.8, 0.8, 0.8))

snake = []
snake_entities = []
food_pos = (0, 0)
current_dir = (1, 0)
pending_dir = (1, 0)
score = 0
game_over = False
step_timer = 0.0


def cell_to_world(col, row):
    return (col - HALF + 0.5, 0, row - HALF + 0.5)


def spawn_food():
    global food_pos
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in snake]
    food_pos = random.choice(free)
    x, _, z = cell_to_world(food_pos[0], food_pos[1])
    food.position = (x, 0, z)


def make_snake_entity(is_head):
    e = Entity(model='cube', color=color.lime if is_head else color.green,
               emissive=color.lime if is_head else color.green,
               scale=(0.9, 0.9, 0.9))
    return e


def sync_snake_entities():
    while len(snake_entities) < len(snake):
        snake_entities.append(make_snake_entity(len(snake_entities) == 0))
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, (col, row) in enumerate(snake):
        x, _, z = cell_to_world(col, row)
        snake_entities[i].position = (x, 0, z)
        snake_entities[i].color = color.lime if i == 0 else color.green
        snake_entities[i].emissive = color.lime if i == 0 else color.green


def reset():
    global snake, snake_entities, current_dir, pending_dir, score, game_over, step_timer
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    current_dir = (1, 0)
    pending_dir = (1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    sync_snake_entities()
    spawn_food()


def step():
    global snake, current_dir, score, game_over
    current_dir = pending_dir
    head = snake[0]
    new_head = (head[0] + current_dir[0], head[1] + current_dir[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over = True
        game_over_text.visible = True
        return

    if new_head in snake[:-1]:
        game_over = True
        game_over_text.visible = True
        return

    eating = new_head == food_pos
    snake.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()

    sync_snake_entities()


def input(key):
    global pending_dir
    key = key.lower()
    if key == 'r':
        reset()
        return
    if game_over:
        return
    mapping = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        d = mapping[key]
        if d[0] == -current_dir[0] and d[1] == -current_dir[1]:
            return
        pending_dir = d


def update():
    global step_timer
    food.rotation_y += time.dt * 2.0
    if game_over:
        return
    step_timer += time.dt
    interval = max(0.07, 0.16 - score * 0.004)
    if step_timer >= interval:
        step_timer = 0.0
        step()


reset()
app.run()
