from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(100, 100, 100, 255))

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(80, 80, 80)
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', position=(0, wall_height / 2, half + wall_thickness / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_height / 2, -half - wall_thickness / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half + wall_thickness / 2, wall_height / 2, 0),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half - wall_thickness / 2, wall_height / 2, 0),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas')

snake_segments = []
snake_entities = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
paused = False
move_timer = 0.0
current_speed = INITIAL_SPEED
move_interval = 1.0 / current_speed

snake_material = lit_with_shadows_shader
head_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def create_snake():
    global snake_segments, snake_entities, direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [
        (start_x, start_z),
        (start_x, start_z - 1),
        (start_x, start_z - 2),
    ]
    direction = (0, 1)
    next_direction = (0, 1)

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    for i, (gx, gz) in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(gx, gz)
        if i == 0:
            seg = Entity(
                model='cube',
                position=(wx, wy, wz),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 200, 0),
                shader=head_material
            )
            eye_l = Entity(model='sphere', scale=0.15, color=color.black,
                           position=(-0.2, 0.15, 0.35), parent=seg)
            eye_r = Entity(model='sphere', scale=0.15, color=color.black,
                           position=(0.2, 0.15, 0.35), parent=seg)
        else:
            shade = max(80, 200 - i * 5)
            seg = Entity(
                model='cube',
                position=(wx, wy, wz),
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, shade, 0),
                shader=snake_material
            )
        snake_entities.append(seg)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    wx, wy, wz = grid_to_world(fx, fz)
    food_entity = Entity(
        model='cube',
        position=(wx, wy, wz),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def update_snake_visuals():
    for i, (gx, gz) in enumerate(snake_segments):
        if i < len(snake_entities):
            wx, wy, wz = grid_to_world(gx, gz)
            snake_entities[i].position = (wx, wy, wz)


def add_segment():
    global snake_entities
    tail = snake_segments[-1]
    wx, wy, wz = grid_to_world(tail[0], tail[1])
    shade = max(80, 200 - len(snake_segments) * 5)
    seg = Entity(
        model='cube',
        position=(wx, wy, wz),
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        color=color.rgb(0, shade, 0),
        shader=snake_material
    )
    snake_entities.append(seg)


def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def restart_game():
    global score, game_over, current_speed, move_interval, game_over_text, speed_text
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global direction, next_direction, snake_segments, score, game_over
    global current_speed, move_interval, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0.0

    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_head = (new_x, new_z)

    if new_head in snake_segments[1:]:
        end_game()
        return

    snake_segments.insert(0, new_head)

    wx, wy, wz = grid_to_world(new_x, new_z)
    if food_entity and abs(food_entity.position.x - wx) < 0.1 and abs(food_entity.position.z - wz) < 0.1:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment()
        spawn_food()

        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        move_interval = 1.0 / current_speed
        speed_text.text = f'Speed: {current_speed:.1f}'
    else:
        snake_segments.pop()

    update_snake_visuals()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt * 3
        food_entity.y = 0.5 + 0.1 * math.sin(time.time() * 3)


import math

create_snake()
spawn_food()

app.run()
