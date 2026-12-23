from ursina import *
import random
import math

GRID = 20
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.06

app = Ursina()

camera.position = (0, 21, -17)
camera.rotation_x = 58
camera.fov = 55

# Board
board = Entity(model='cube', scale=(20.5, 0.3, 20.5), color=color.rgb(24, 28, 38), y=-0.15)

for i in range(-9, 10):
    Entity(model='cube', scale=(0.05, 0.02, 20), color=color.rgb(40, 46, 60), position=(i, 0.02, 0))
    Entity(model='cube', scale=(20, 0.02, 0.05), color=color.rgb(40, 46, 60), position=(0, 0.02, i))

# Border
Entity(model='cube', scale=(20.8, 0.35, 0.35), color=color.lime, position=(0, 0.1, -10.15))
Entity(model='cube', scale=(20.8, 0.35, 0.35), color=color.lime, position=(0, 0.1, 10.15))
Entity(model='cube', scale=(0.35, 0.35, 20.8), color=color.lime, position=(-10.15, 0.1, 0))
Entity(model='cube', scale=(0.35, 0.35, 20.8), color=color.lime, position=(10.15, 0.1, 0))

score_text = Text(text='Score: 0', position=(0.9, 0.42), origin=(1, 0), scale=1.6, color=color.white)
game_over_text = Text(text='GAME OVER - Press R to restart', position=(0, 0), origin=(0.5, 0.5),
                     scale=3, color=color.red, visible=False)

snake = []
snake_entities = []
direction = (1, 0)
pending = (1, 0)
score = 0
game_over = False
timer = 0.0
step_interval = BASE_INTERVAL
food = (0, 0)
food_entity = None


def wx(c):
    return c - (GRID - 1) / 2


def wz(r):
    return r - (GRID - 1) / 2


def make_segment():
    return Entity(model='cube', scale=(0.88, 0.5, 0.88), color=color.rgb(60, 200, 80), y=0.26)


def update_score_text():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food, food_entity
    occupied = set(snake)
    free = [(c, r) for r in range(GRID) for c in range(GRID) if (c, r) not in occupied]
    if not free:
        return
    food = random.choice(free)
    if food_entity is not None:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.55, 0.55, 0.55), color=color.rgb(255, 70, 70),
                        position=(wx(food[0]), 0.32, wz(food[1])))


def sync_snake_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(make_segment())
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, (c, r) in enumerate(snake):
        e = snake_entities[i]
        e.position = (wx(c), 0.26, wz(r))
        e.color = color.rgb(140, 255, 120) if i == 0 else color.rgb(55, 190, 75)


def reset_game():
    global snake, snake_entities, direction, pending, score, game_over, timer, step_interval, food_entity
    for e in snake_entities:
        destroy(e)
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake_entities = []
    snake = [(9, 10), (8, 10), (7, 10)]  # head first
    direction = (1, 0)
    pending = (1, 0)
    score = 0
    game_over = False
    timer = 0.0
    step_interval = BASE_INTERVAL
    game_over_text.visible = False
    spawn_food()
    sync_snake_entities()
    update_score_text()


def end_game():
    global game_over
    game_over = True
    game_over_text.visible = True


def move_step():
    global snake, score, step_interval, direction, pending, food_entity
    direction = pending

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        end_game()
        return

    ate = new_head == food
    if ate:
        new_snake = [new_head] + snake
    else:
        new_snake = [new_head] + snake[:-1]

    # Self collision: exclude the tail cell if it is leaving this step.
    if new_head in set(new_snake[1:]):
        end_game()
        return

    snake = new_snake

    if ate:
        score += 1
        step_interval = max(MIN_INTERVAL, BASE_INTERVAL * (0.95 ** score))
        spawn_food()
        update_score_text()

    sync_snake_entities()


def input(key):
    global pending, game_over
    if key == 'r':
        reset_game()
        return
    if game_over:
        return

    dirs = {
        'left arrow': (-1, 0),
        'a': (-1, 0),
        'right arrow': (1, 0),
        'd': (1, 0),
        'up arrow': (0, 1),
        'w': (0, 1),
        'down arrow': (0, -1),
        's': (0, -1),
    }

    if key in dirs:
        nd = dirs[key]
        if nd != (-direction[0], -direction[1]):
            pending = nd


def update():
    if food_entity is not None:
        food_entity.rotation_y += time.dt * 2.5
        s = 0.55 + 0.12 * math.sin(time.time * 5)
        food_entity.scale = (s, s, s)

    if game_over:
        return

    timer += time.dt
    if timer >= step_interval:
        timer -= step_interval
        move_step()


reset_game()

app.run()
