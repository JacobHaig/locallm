import random
from ursina import *

GRID = 20
CELL = 1.0
OFFSET = -(GRID * CELL) / 2.0 + CELL / 2.0

app = Ursina()

# Camera looking down at an angle
camera.position = (0, 26, 18)
camera.rotation = (55, 0, 0)
camera.look_at(Vec3(0, 0, 0))

# Lighting
DirectionalLights[0].rotation = (-50, -30, 0)

# Board base
board = Entity(
    parent=scene,
    model='cube',
    scale=(GRID * CELL + 1, 0.5, GRID * CELL + 1),
    position=(0, -0.5, 0),
    color=color.dark_gray,
    collider=None,
)

# Grid lines / cells
cell_entities = []
for x in range(GRID):
    for z in range(GRID):
        e = Entity(
            parent=scene,
            model='cube',
            scale=(CELL * 0.92, 0.1, CELL * 0.92),
            position=(OFFSET + x * CELL, 0.05, OFFSET + z * CELL),
            color=color.rgb(40, 45, 55) if (x + z) % 2 == 0 else color.rgb(55, 62, 75),
        )
        cell_entities.append(e)

# Walls
wall_mat = color.rgb(120, 40, 40)
walls = []
for i in range(GRID + 1):
    walls.append(Entity(model='cube', scale=(CELL, 1.2, CELL), position=(OFFSET - CELL / 2, 0.6, OFFSET - CELL / 2 + i * CELL), color=wall_mat))
    walls.append(Entity(model='cube', scale=(CELL, 1.2, CELL), position=(OFFSET - CELL / 2, 0.6, OFFSET + GRID * CELL - CELL / 2 + i * CELL), color=wall_mat))
    walls.append(Entity(model='cube', scale=(CELL, 1.2, CELL), position=(OFFSET - CELL / 2 + i * CELL, 0.6, OFFSET - CELL / 2), color=wall_mat))
    walls.append(Entity(model='cube', scale=(CELL, 1.2, CELL), position=(OFFSET - CELL / 2 + i * CELL, 0.6, OFFSET + GRID * CELL - CELL / 2), color=wall_mat))

def grid_to_world(pos):
    return Vec3(OFFSET + pos[0] * CELL, 0.6, OFFSET + pos[1] * CELL)

# UI
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.9),
    scale=2.2,
    origin=(-1, 1),
    color=color.white,
    background=True,
)
speed_text = Text(
    text='Speed: 1.0',
    position=(-0.85, 0.78),
    scale=1.4,
    origin=(-1, 1),
    color=color.light_gray,
    background=True,
)
title_text = Text(
    text='SNAKE  -  Arrow Keys / WASD  -  R to Restart',
    position=(0, 0.92),
    scale=1.2,
    origin=(0, 1),
    color=color.white,
    background=True,
)
game_over_text = Text(
    text='',
    position=(0, 0),
    scale=3.5,
    origin=(0, 0),
    color=color.red,
    background=True,
    visible=False,
)
final_score_text = Text(
    text='',
    position=(0, -0.15),
    scale=2.0,
    origin=(0, 0),
    color=color.white,
    background=True,
    visible=False,
)

# Game state
snake = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
food_entity = None
snake_entities = []
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.22
min_interval = 0.07

def create_snake_entity(is_head=False):
    e = Entity(
        parent=scene,
        model='cube',
        scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
        color=color.lime if is_head else color.green,
    )
    return e

def rebuild_snake_visuals():
    # Remove old
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    for i, pos in enumerate(snake):
        e = create_snake_entity(is_head=(i == 0))
        e.position = grid_to_world(pos)
        snake_entities.append(e)

def spawn_food():
    global food_pos, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        parent=scene,
        model='cube',
        scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
        position=grid_to_world(food_pos),
        color=color.red,
    )
    food_entity.animate_scale((CELL * 0.85, CELL * 0.85, CELL * 0.85), duration=0.15, curve='ease_out')

def reset_game():
    global snake, direction, pending_direction, score, game_over, move_timer, move_interval
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = 0.22
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0'
    game_over_text.visible = False
    final_score_text.visible = False
    rebuild_snake_visuals()
    spawn_food()

def set_direction(new_dir):
    global pending_direction
    if game_over:
        return
    # Prevent reversing into itself
    if new_dir[0] == -direction[0] and new_dir[1] == -direction[1]:
        return
    pending_direction = new_dir

def do_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.visible = True
    final_score_text.text = f'Final Score: {score}   Press R to Restart'
    final_score_text.visible = True
    if snake_entities:
        snake_entities[0].color = color.red

def step():
    global direction, snake, score, move_interval
    direction = pending_direction
    head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    # Wall collision
    if not (0 <= head[0] < GRID and 0 <= head[1] < GRID):
        do_game_over()
        return

    # Self collision
    if head in snake:
        do_game_over()
        return

    snake.insert(0, head)

    if head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        # Speed increases gradually
        move_interval = max(min_interval, move_interval - 0.008)
        speed_text.text = f'Speed: {0.22 / move_interval:.1f}x'
        spawn_food()
    else:
        snake.pop()

    rebuild_snake_visuals()

def input(key):
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('right', 'd'):
        set_direction((1, 0))
    elif key in ('left', 'a'):
        set_direction((-1, 0))
    elif key in ('up', 'w'):
        set_direction((0, -1))
    elif key in ('down', 's'):
        set_direction((0, 1))

def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()
    if food_entity:
        food_entity.rotation.y += time.dt * 120
        food_entity.position.y = 0.6 + sin(time.dt * 5 + 1) * 0.05

reset_game()
app.run()
