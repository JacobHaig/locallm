from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = Vec3(0, 0, 0)
food_entity = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body_entities = []
snake_head_entity = None
grid_lines = []
board = None
walls = []
score_text = None
game_over_text = None
restart_text = None

def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)

def world_to_grid(entity):
    gx = int(entity.x / CELL_SIZE + GRID_SIZE / 2)
    gz = int(entity.z / CELL_SIZE + GRID_SIZE / 2)
    return gx, gz

def create_board():
    global board
    board = Entity(
        model='cube',
        position=(0, 0, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )

def create_walls():
    global walls
    wall_color = color.rgb(60, 60, 60)
    wall_height = 1.0
    wall_thickness = 0.3
    half = GRID_SIZE * CELL_SIZE / 2

    positions_scales = [
        ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ]

    for pos, sc in positions_scales:
        w = Entity(
            model='cube',
            position=pos,
            scale=sc,
            color=wall_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        walls.append(w)

def create_grid_lines():
    global grid_lines
    half = GRID_SIZE * CELL_SIZE / 2
    for i in range(GRID_SIZE + 1):
        offset = -half + i * CELL_SIZE
        line_h = Entity(
            model='cube',
            position=(0, 0.06, offset),
            scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
            color=color.rgb(50, 120, 50),
            unlit=True
        )
        line_v = Entity(
            model='cube',
            position=(offset, 0.06, 0),
            scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
            color=color.rgb(50, 120, 50),
            unlit=True
        )
        grid_lines.append(line_h)
        grid_lines.append(line_v)

def create_snake_head():
    global snake_head_entity
    snake_head_entity = Entity(
        model='cube',
        scale=(0.9, 0.9, 0.9),
        color=color.rgb(0, 200, 50),
        shader=lit_with_shadows_shader,
        collider='box'
    )
    # Add eyes
    eye_l = Entity(parent=snake_head_entity, model='sphere', scale=(0.15, 0.15, 0.15),
                  position=(0.2, 0.2, 0.35), color=color.white)
    eye_r = Entity(parent=snake_head_entity, model='sphere', scale=(0.15, 0.15, 0.15),
                  position=(-0.2, 0.2, 0.35), color=color.white)
    pupil_l = Entity(parent=eye_l, model='sphere', scale=(0.08, 0.08, 0.08),
                     position=(0.03, 0, 0.05), color=color.black)
    pupil_r = Entity(parent=eye_r, model='sphere', scale=(0.08, 0.08, 0.08),
                     position=(-0.03, 0, 0.05), color=color.black)

def create_snake_segment(position):
    seg = Entity(
        model='cube',
        position=position,
        scale=(0.85, 0.85, 0.85),
        color=color.rgb(0, 160, 40),
        shader=lit_with_shadows_shader
    )
    snake_body_entities.append(seg)
    return seg

def spawn_food():
    global food_position, food_entity
    occupied = set()
    for seg in snake_segments:
        occupied.add((seg[0], seg[1]))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    pos = random.choice(free_cells)
    food_position = Vec3(pos[0], pos[1])

    if food_entity:
        destroy(food_entity)

    food_entity = Entity(
        model='cube',
        position=grid_to_world(pos[0], pos[1]),
        scale=(0.7, 0.7, 0.7),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5

def create_ui():
    global score_text, game_over_text, restart_text
    score_text = Text(
        text=f'Score: 0',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white
    )
    game_over_text = Text(
        text='',
        position=(0, 0.05),
        origin=(0, 0),
        scale=2.5,
        color=color.red
    )
    restart_text = Text(
        text='',
        position=(0, -0.1),
        origin=(0, 0),
        scale=1.5,
        color=color.yellow
    )

def update_score():
    global score_text
    score_text.text = f'Score: {score}'

def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'

def restart_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, snake_body_entities, food_entity
    global game_over_text, restart_text

    game_over = False
    game_over_text.text = ''
    restart_text.text = ''

    snake_segments = []
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    move_timer = 0
    current_speed = BASE_SPEED

    for seg in snake_body_entities:
        destroy(seg)
    snake_body_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        snake_segments.append((start_x - i, start_z))

    snake_head_entity.position = grid_to_world(snake_segments[0][0], snake_segments[0][1])

    update_score()
    spawn_food()

def get_input_direction():
    global next_direction

    if held_keys['up arrow'] or held_keys['w']:
        new_dir = Vec3(0, 0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = Vec3(0, 0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = Vec3(1, 0, 0)
    else:
        return None

    # Prevent reversing
    if new_dir + snake_direction == Vec3(0, 0, 0):
        return None

    return new_dir

def move_snake():
    global snake_segments, snake_direction, score, current_speed, food_position

    direction = get_input_direction()
    if direction:
        next_direction = direction

    snake_direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if new_head in snake_segments:
        end_game()
        return

    # Move snake
    snake_segments.insert(0, new_head)

    # Check food
    if new_head == (int(food_position.x), int(food_position.z)):
        score += 1
        update_score()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        snake_segments.pop()

    # Update visuals
    snake_head_entity.position = grid_to_world(snake_segments[0][0], snake_segments[0][1])

    # Rebuild body segments
    while len(snake_body_entities) < len(snake_segments) - 1:
        create_snake_segment(Vec3(0, 0.5, 0))
    while len(snake_body_entities) > len(snake_segments) - 1:
        seg = snake_body_entities.pop()
        destroy(seg)

    for i, seg_pos in enumerate(snake_segments[1:], 1):
        snake_body_entities[i - 1].position = grid_to_world(seg_pos[0], seg_pos[1])
        # Gradient color for body
        t = i / max(len(snake_segments) - 1, 1)
        g = int(160 - t * 60)
        snake_body_entities[i - 1].color = color.rgb(0, g, 40)

def input(key):
    if key == 'r':
        if game_over:
            restart_game()

def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    # Animate food
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 3)) * 0.2

# Setup
create_board()
create_walls()
create_grid_lines()
create_snake_head()
create_ui()

# Initial snake
start_x = GRID_SIZE // 2
start_z = GRID_SIZE // 2
for i in range(3):
    snake_segments.append((start_x - i, start_z))

snake_head_entity.position = grid_to_world(snake_segments[0][0], snake_segments[0][1])

spawn_food()

# Camera setup
EditorCamera(fov=60, position=(0, 22, -18), rotation=(50, 0, 0))

app.run()
