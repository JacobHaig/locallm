from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction.light.color = color.rgb(200, 200, 255)
Direction.light.rotation = (50, -30, 0)
Direction.light.shadow = True

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = []
half = GRID_SIZE * CELL_SIZE / 2
for i in range(GRID_SIZE + 1):
    offset = -half + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, offset),
        color=color.rgb(50, 120, 50),
        unlit=True
    )
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.rgb(50, 120, 50),
        unlit=True
    )

wall_thickness = 0.3
wall_height = 0.8
wall_color = color.rgb(100, 60, 30)

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)

game_over_text = Text(text='', position=(0, 0.05), scale=4, color=color.red,
                      origin='center', enabled=False)

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
paused = False
move_timer = 0.0
current_speed = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_z),
            color=color.lime,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        snake_segments.append(seg)
    snake_direction = RIGHT
    next_direction = RIGHT


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
    occupied = set()
    for seg in snake_segments:
        wx, wy, wz = seg.position
        gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gz = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        occupied.add((gx, gz))

    free_cells = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free_cells.append((gx, gz))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(food_position[0], food_position[1]),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.35


def get_snake_grid_positions():
    positions = []
    for seg in snake_segments:
        wx, wy, wz = seg.position
        gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gz = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        positions.append((gx, gz))
    return positions


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True
    for seg in snake_segments:
        seg.color = color.rgb(150, 50, 50)
    if food_entity:
        food_entity.color = color.rgb(150, 50, 50)


def restart_game():
    global score, game_over, current_speed, move_timer
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
    snake_segments = []
    food_entity = None
    food_position = None
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    create_snake()
    spawn_food()


def add_segment():
    last = snake_segments[-1]
    wx, wy, wz = last.position
    gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    gz = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))

    new_gx = gx + int(next_direction.x)
    new_gz = gz + int(next_direction.z)

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(new_gx, new_gz),
        color=color.lime,
        shader=lit_with_shadows_shader
    )
    snake_segments.append(new_seg)


def move_snake():
    global score, current_speed, food_position

    next_dir = next_direction
    if next_dir != OPPOSITE[snake_direction]:
        snake_direction = next_dir

    head = snake_segments[0]
    wx, wy, wz = head.position
    head_gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    head_gz = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))

    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    body_positions = get_snake_grid_positions()
    tail = body_positions[-1]
    body_positions.remove(tail)

    if (new_gx, new_gz) in body_positions:
        end_game()
        return

    ate_food = (new_gx == food_position[0] and new_gz == food_position[1])

    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        pwx, pwy, pwz = prev.position
        pgx = int(round(pwx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        pgz = int(round(pwz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        snake_segments[i].position = grid_to_world(pgx, pgz)

    head.position = grid_to_world(new_gx, new_gz)

    if ate_food:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {int(current_speed)}'
        add_segment()
        spawn_food()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if next_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if next_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if next_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if next_direction != LEFT:
            next_direction = RIGHT


def update(input_dt):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    interval = 1.0 / current_speed

    if move_timer >= interval:
        move_timer -= interval
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + abs(sin(time.time() * 3)) * 0.15


create_snake()
spawn_food()

app.run()
