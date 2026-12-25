import math
import random
from ursina import Ursina, Entity, Text, color, camera, time

app = Ursina()

GRID = 20
START_INTERVAL = 0.18
MIN_INTERVAL = 0.06

camera.position = (0, 20, -14)
camera.rotation_x = 55

board = Entity(model='plane', scale=(GRID, GRID), color=color.dark_gray, position=(0, -0.05, 0))
border_color = color.gray
Entity(model='cube', scale=(GRID + 0.5, 0.5, 0.5), color=border_color, position=(0, 0.25, -GRID / 2 - 0.25))
Entity(model='cube', scale=(GRID + 0.5, 0.5, 0.5), color=border_color, position=(0, 0.25, GRID / 2 + 0.25))
Entity(model='cube', scale=(0.5, 0.5, GRID + 0.5), color=border_color, position=(-GRID / 2 - 0.25, 0.25, 0))
Entity(model='cube', scale=(0.5, 0.5, GRID + 0.5), color=border_color, position=(GRID / 2 + 0.25, 0.25, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.85), scale=2, origin=(0, 0), color=color.white)
game_over_text = Text(text='GAME OVER - Press R', position=(0, 0), scale=3, origin=(0, 0), color=color.red, visible=False)

food_entity = Entity(model='cube', color=color.red, scale=0.8)

snake = []
snake_entities = []
direction = (1, 0)
pending_dir = (1, 0)
food = (0, 0)
score = 0
interval = START_INTERVAL
step_timer = 0
game_over = False


def cell_pos(x, z):
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    food = random.choice(free)
    food_entity.position = cell_pos(food[0], food[1])


def game_over_now():
    global game_over
    game_over = True
    game_over_text.visible = True


def reset_game():
    global snake, direction, pending_dir, score, interval, step_timer, game_over
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    interval = START_INTERVAL
    step_timer = 0
    game_over = False
    game_over_text.visible = False
    for i, (x, z) in enumerate(snake):
        e = Entity(model='cube', color=color.lime if i == 0 else color.green,
                   position=cell_pos(x, z), scale=0.9)
        snake_entities.append(e)
    spawn_food()
    update_score()


def do_step():
    global snake, direction, score, interval
    if pending_dir != (-direction[0], -direction[1]):
        direction = pending_dir

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over_now()
        return

    eating = (new_head == food)
    body_check = snake if eating else snake[:-1]
    if new_head in body_check:
        game_over_now()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        interval = max(MIN_INTERVAL, interval - 0.01)
        spawn_food()
        e = Entity(model='cube', color=color.green, position=cell_pos(new_head[0], new_head[1]), scale=0.9)
        snake_entities.append(e)
    else:
        snake.pop()
        snake_entities.pop()

    for i, (x, z) in enumerate(snake):
        snake_entities[i].position = cell_pos(x, z)
        snake_entities[i].color = color.lime if i == 0 else color.green

    update_score()


def input(key):
    global pending_dir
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
    if not game_over:
        step_timer += time.dt
        if step_timer >= interval:
            step_timer = 0
            do_step()
    food_entity.scale = 0.7 + 0.25 * (math.sin(time.time * 6) * 0.5 + 0.5)


reset_game()
app.run()
