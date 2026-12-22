from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = None
food_entity = None
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_entities = []
wall_entities = []
ground = None
score_text = None
game_over_text = None
restart_text = None
direction_text = None

def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)

def create_board():
    global ground
    ground = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        y=-0.05,
        color=color.rgb(34, 85, 34),
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE)
    )
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            position=(pos, 0.01, 0),
            scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.rgb(50, 120, 50)
        )
        Entity(
            model='cube',
            position=(0, 0.01, pos),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
            color=color.rgb(50, 120, 50)
        )

def create_walls():
    global wall_entities
    wall_entities = []
    wall_color = color.rgb(100, 100, 100)
    wall_height = 1.0
    half = GRID_SIZE * CELL_SIZE / 2

    for i in range(GRID_SIZE):
        pos_along = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        # North wall
        e = Entity(model='cube', position=(pos_along, wall_height / 2, -half),
                   scale=(CELL_SIZE, wall_height, 0.3), color=wall_color)
        wall_entities.append(e)
        # South wall
        e = Entity(model='cube', position=(pos_along, wall_height / 2, half),
                   scale=(CELL_SIZE, wall_height, 0.3), color=wall_color)
        wall_entities.append(e)
        # West wall
        e = Entity(model='cube', position=(-half, wall_height / 2, pos_along),
                   scale=(0.3, wall_height, CELL_SIZE), color=wall_color)
        wall_entities.append(e)
        # East wall
        e = Entity(model='cube', position=(half, wall_height / 2, pos_along),
                   scale=(0.3, wall_height, CELL_SIZE), color=wall_color)
        wall_entities.append(e)

def create_snake():
    global snake_segments, snake_entities, snake_direction, next_direction
    snake_segments = []
    snake_entities = []
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gy = start_y
        snake_segments.append((gx, gy))
        world_pos = grid_to_world(gx, gy)
        head_color = color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0)
        e = Entity(
            model='cube',
            position=world_pos,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=head_color
        )
        snake_entities.append(e)

def spawn_food():
    global food_position, food_entity
    occupied = set(snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    world_pos = grid_to_world(*food_position)

    if food_entity:
        destroy(food_entity)

    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 30, 30)
    )

def create_ui():
    global score_text, game_over_text, restart_text, direction_text
    score_text = Text(
        text=f'Score: 0',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white
    )
    game_over_text = Text(
        text='',
        position=(0, 0.05),
        scale=2.5,
        color=color.red,
        anchor='center'
    )
    restart_text = Text(
        text='',
        position=(0, -0.1),
        scale=1.5,
        color=color.yellow,
        anchor='center'
    )
    direction_text = Text(
        text='Arrow Keys / WASD to move',
        position=(0, -0.45),
        scale=1.0,
        color=color.rgb(200, 200, 200),
        anchor='center'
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
    global score, game_over, current_speed, move_timer
    global food_entity, game_over_text, restart_text

    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    game_over_text.text = ''
    restart_text.text = ''

    create_snake()
    spawn_food()
    update_score()

def is_opposite(d1, d2):
    return (d1.x + d2.x == 0 and d1.y + d2.y == 0) or \
           (d1.x == d2.x and d1.y == d2.y)

def input(key):
    global snake_direction, next_direction

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        new_dir = Vec3(0, 0, -1)
        if not is_opposite(snake_direction, new_dir):
            next_direction = new_dir
    elif key in ('down arrow', 's'):
        new_dir = Vec3(0, 0, 1)
        if not is_opposite(snake_direction, new_dir):
            next_direction = new_dir
    elif key in ('left arrow', 'a'):
        new_dir = Vec3(-1, 0, 0)
        if not is_opposite(snake_direction, new_dir):
            next_direction = new_dir
    elif key in ('right arrow', 'd'):
        new_dir = Vec3(1, 0, 0)
        if not is_opposite(snake_direction, new_dir):
            next_direction = new_dir

def move_snake():
    global snake_direction, next_direction, food_position, score, current_speed

    snake_direction = next_direction

    head_x, head_y = snake_segments[0]
    new_x = head_x + int(snake_direction.x)
    new_y = head_y + int(snake_direction.z)

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if (new_x, new_y) in snake_segments:
        end_game()
        return

    # Move snake
    snake_segments.insert(0, (new_x, new_y))

    # Check food
    ate = False
    if (new_x, new_y) == food_position:
        score += 1
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        update_score()
        spawn_food()
        ate = True

    if not ate:
        snake_segments.pop()

    # Update visuals
    for i, (gx, gy) in enumerate(snake_segments):
        world_pos = grid_to_world(gx, gy)
        if i < len(snake_entities):
            snake_entities[i].position = world_pos
            if i == 0:
                snake_entities[i].color = color.rgb(0, 220, 0)
            else:
                t = i / max(len(snake_segments) - 1, 1)
                r = int(0 + t * 0)
                g = int(180 - t * 80)
                b = int(0 + t * 0)
                snake_entities[i].color = color.rgb(r, g, b)
        else:
            e = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 160, 0)
            )
            snake_entities.append(e)

def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    # Rotate food for visual effect
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time * 3))

# Setup
create_board()
create_walls()
create_snake()
create_ui()
spawn_food()

# Camera setup - angled top-down view
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# Lighting
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)

app.run()
