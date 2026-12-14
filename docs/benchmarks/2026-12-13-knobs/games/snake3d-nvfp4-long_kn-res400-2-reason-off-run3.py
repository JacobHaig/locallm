from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.08
SPEED_STEP = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID * CELL + 1, 0.1, GRID * CELL + 1),
    y=-0.05,
    color=color.from_hex('#2a2a3a'),
    texture='white_cube',
    texture_scale=(GRID, GRID)
)

grid_lines = Entity(parent=floor)
for i in range(GRID + 1):
    Entity(parent=grid_lines, model='cube', position=(-GRID * CELL / 2 + i * CELL, 0.01, 0),
           scale=(0.02, 0.02, GRID * CELL), color=color.from_hex('#3a3a4a'))
    Entity(parent=grid_lines, model='cube', position=(0, 0.01, -GRID * CELL / 2 + i * CELL),
           scale=(GRID * CELL, 0.02, 0.02), color=color.from_hex('#3a3a4a'))

for x, z in [(-GRID * CELL / 2, 0), (GRID * CELL / 2, 0), (0, -GRID * CELL / 2), (0, GRID * CELL / 2)]:
    Entity(model='cube', position=(x, 0.3, z),
           scale=(0.3 if x == 0 else 0.3, 0.6, GRID * CELL if z == 0 else 0.3) if x != 0 else (GRID * CELL, 0.6, 0.3),
           color=color.from_hex('#5a5a7a'))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
title_text = Text(text='3D SNAKE', position=(0, 0.48), scale=2.5, color=color.green,
                  origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    wx = (gx - GRID / 2 + 0.5) * CELL
    wz = (gz - GRID / 2 + 0.5) * CELL
    return wx, wz


def create_snake():
    global snake_segments, snake_body
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):
        gx = start_x - i
        gz = start_z
        wx, wz = grid_to_world(gx, gz)
        seg = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                     position=(wx, CELL * 0.45, wz),
                     color=color.from_hex('#00cc44'))
        snake_segments.append(seg)
        snake_body.append((gx, gz))


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    free = []
    occupied = set(snake_body)
    for gx in range(GRID):
        for gz in range(GRID):
            if (gx, gz) not in occupied:
                free.append((gx, gz))
    if not free:
        end_game()
        return
    gx, gz = random.choice(free)
    wx, wz = grid_to_world(gx, gz)
    food_entity = Entity(model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                         position=(wx, CELL * 0.5, wz),
                         color=color.from_hex('#ff4444'))
    food_entity.rotation_y = 45


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\n\nPress R to restart'
    game_over_text.enabled = True
    title_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#880000')
    if food_entity:
        food_entity.color = color.from_hex('#880000')


def restart():
    global score, game_over, direction, next_direction, current_speed, move_interval, move_timer
    score = 0
    game_over = False
    direction = (1, 0)
    next_direction = (1, 0)
    current_speed = SPEED_START
    move_interval = SPEED_START
    move_timer = 0.0
    game_over_text.enabled = False
    title_text.enabled = False
    score_text.text = 'Score: 0'
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input_dt):
    global direction, next_direction, score, game_over, current_speed, move_interval, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0.0

    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID or new_z < 0 or new_z >= GRID:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)
    new_seg = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                     position=(wx, CELL * 0.45, wz),
                     color=color.from_hex('#00cc44'))
    snake_segments.append(new_seg)

    ate = False
    if food_entity and new_x == int((food_entity.x / CELL) + GRID / 2 - 0.5) and \
       new_z == int((food_entity.z / CELL) + GRID / 2 - 0.5):
        ate = True

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        spawn_food()
        current_speed = max(SPEED_MIN, current_speed - SPEED_STEP)
        move_interval = current_speed
        speed_text.text = f'Speed: {1.0 / move_interval:.1f} steps/s'
    else:
        old_seg = snake_segments.pop(0)
        destroy(old_seg)
        snake_body.pop(0)

    for i, seg in enumerate(snake_segments):
        ratio = i / max(len(snake_segments) - 1, 1)
        g = int(200 - 100 * ratio)
        r = int(50 * ratio)
        seg.color = color.rgb(r, g, 50)

    if food_entity:
        food_entity.rotation_y += 90 * time.dt * 5
        food_entity.y = CELL * 0.5 + 0.1 * sin(time.time() * 3)


create_snake()
spawn_food()

app.run()
