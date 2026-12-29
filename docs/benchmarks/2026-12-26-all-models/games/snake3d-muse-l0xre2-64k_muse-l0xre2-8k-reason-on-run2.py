from ursina import *
import random
import time
import math

GRID_MIN = -10
GRID_MAX = 9

snake_positions = [(0, 0), (-1, 0), (-2, 0)]
direction = (1, 0)
pending_direction = None
food_position = (2, 0)
food_entity = None
segment_entities = []
score = 0
move_interval = 0.22
last_move_time = time.time()
game_over = False


def create_board():
    Entity(
        model='cube',
        scale=(20.4, 0.5, 20.4),
        position=(-0.5, -0.25, -0.5),
        color=color.gray,
    )
    for i in range(GRID_MIN, GRID_MAX + 2):
        Entity(
            model='cube',
            scale=(0.06, 0.04, 20),
            position=(i, 0.02, -0.5),
            color=color.black,
        )
        Entity(
            model='cube',
            scale=(20, 0.04, 0.06),
            position=(-0.5, 0.02, i),
            color=color.black,
        )
    Entity(model='cube', scale=(20.4, 1.0, 0.6), position=(-0.5, 0.5, -10.5), color=color.orange)
    Entity(model='cube', scale=(20.4, 1.0, 0.6), position=(-0.5, 0.5, 9.5), color=color.orange)
    Entity(model='cube', scale=(0.6, 1.0, 20.4), position=(-10.5, 0.5, -0.5), color=color.orange)
    Entity(model='cube', scale=(0.6, 1.0, 20.4), position=(9.5, 0.5, -0.5), color=color.orange)


def refresh_snake_visuals():
    while len(segment_entities) < len(snake_positions):
        segment_entities.append(Entity(model='cube', scale=0.9, color=color.green))
    while len(segment_entities) > len(snake_positions):
        segment_entities.pop().destroy()
    for i, (x, z) in enumerate(snake_positions):
        e = segment_entities[i]
        e.position = (x, 0.45, z)
        e.color = color.yellow if i == 0 else color.green
        e.scale = (0.95, 0.95, 0.95) if i == 0 else (0.9, 0.9, 0.9)


def spawn_food():
    global food_position, food_entity
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    while True:
        x = random.randint(GRID_MIN, GRID_MAX)
        z = random.randint(GRID_MIN, GRID_MAX)
        if (x, z) not in snake_positions:
            break
    food_position = (x, z)
    food_entity = Entity(
        model='cube',
        scale=0.7,
        color=color.red,
        position=(x, 0.35, z),
    )


def update_score_text():
    score_text.text = f'Score: {score}'


def show_game_over():
    game_over_text.text = f'Game Over!\nScore: {score}\nPress R to restart'
    game_over_text.visible = True


def do_step():
    global direction, pending_direction, game_over, score, move_interval
    if pending_direction is not None:
        direction = pending_direction
        pending_direction = None
    new_head = (snake_positions[0][0] + direction[0], snake_positions[0][1] + direction[1])
    if new_head[0] < GRID_MIN or new_head[0] > GRID_MAX or new_head[1] < GRID_MIN or new_head[1] > GRID_MAX:
        game_over = True
        show_game_over()
        return
    eats = new_head == food_position
    body_to_check = snake_positions if eats else snake_positions[:-1]
    if new_head in body_to_check:
        game_over = True
        show_game_over()
        return
    snake_positions.insert(0, new_head)
    if eats:
        score += 1
        move_interval = max(0.08, move_interval * 0.94)
        spawn_food()
        update_score_text()
    else:
        snake_positions.pop()
    refresh_snake_visuals()


def reset_game():
    global snake_positions, direction, pending_direction, score, move_interval, last_move_time, game_over
    snake_positions = [(0, 0), (-1, 0), (-2, 0)]
    direction = (1, 0)
    pending_direction = None
    score = 0
    move_interval = 0.22
    game_over = False
    last_move_time = time.time()
    for e in list(segment_entities):
        e.destroy()
    segment_entities.clear()
    refresh_snake_visuals()
    spawn_food()
    update_score_text()
    game_over_text.visible = False


def input(key):
    global pending_direction, game_over
    if key in ('r', 'R'):
        if game_over:
            reset_game()
        return
    if game_over:
        return
    new_direction = None
    if key in ('up', 'w'):
        new_direction = (0, -1)
    elif key in ('down', 's'):
        new_direction = (0, 1)
    elif key in ('left', 'a'):
        new_direction = (-1, 0)
    elif key in ('right', 'd'):
        new_direction = (1, 0)
    else:
        return
    current = pending_direction if pending_direction is not None else direction
    if new_direction == (-current[0], -current[1]):
        return
    pending_direction = new_direction


def update():
    global last_move_time
    if game_over:
        return
    if food_entity is not None:
        food_entity.position.y = 0.35 + 0.05 * math.sin(time.time() * 4)
    if time.time() - last_move_time >= move_interval:
        last_move_time = time.time()
        do_step()


app = Ursina()
window.title = '3D Snake'
camera.position = (0, 26, 22)
camera.look_at((-0.5, 0, -0.5))
camera.fov = 55

create_board()

score_text = Text(
    text='Score: 0',
    position=(0, 0.45),
    scale_text=2,
    color=color.white,
    parent=camera.ui,
)
instructions_text = Text(
    text='Arrow keys / WASD to move - R to restart',
    position=(0, -0.45),
    scale_text=1.5,
    color=color.white,
    parent=camera.ui,
)
game_over_text = Text(
    text='',
    position=(0, 0),
    scale_text=3,
    color=color.red,
    parent=camera.ui,
)
game_over_text.visible = False

reset_game()

app.run()
