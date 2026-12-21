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

snake_positions = []
snake_direction = RIGHT
next_direction = RIGHT
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_segments = []
food_entity = None
score_text = None
game_over_text = None
restart_text = None
snake_body_entities = []
grid_lines = []


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def world_to_grid(pos):
    gx = int(pos.x / CELL_SIZE + GRID_SIZE / 2)
    gy = int(pos.z / CELL_SIZE + GRID_SIZE / 2)
    return gx, gy


def create_board():
    floor = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, 0, 0),
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )

    wall_color = color.rgb(60, 60, 60)
    wall_height = 0.5
    half = GRID_SIZE * CELL_SIZE / 2

    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
        position=(0, wall_height / 2, half + 0.1),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
        position=(0, wall_height / 2, -half - 0.1),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
        position=(half + 0.1, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
        position=(-half - 0.1, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )

    grid_color = color.rgb(50, 100, 50)
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
            position=(pos, 0.06, 0),
            color=grid_color,
            unlit=True
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
            position=(0, 0.06, pos),
            color=grid_color,
            unlit=True
        )


def create_snake():
    global snake_positions, snake_segments, snake_body_entities
    snake_positions = []
    snake_body_entities = []

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_positions.append((gx, start_y))

    for i, (gx, gy) in enumerate(snake_positions):
        world_pos = grid_to_world(gx, gy)
        if i == 0:
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=world_pos,
                color=color.rgb(0, 200, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
        else:
            shade = max(100, 200 - i * 15)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=world_pos,
                color=color.rgb(0, shade, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
        snake_body_entities.append(seg)


def spawn_food():
    global food_position, food_entity
    occupied = set(snake_positions)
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
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=world_pos,
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader,
        collider='box'
    )


def create_ui():
    global score_text, game_over_text, restart_text
    score_text = Text(
        text=f'Score: 0',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )
    game_over_text = Text(
        text='',
        position=(0, 0.05),
        origin=(0, 0),
        scale=3,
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
    global snake_direction, next_direction, score, game_over, current_speed
    global move_timer, game_over_text, restart_text

    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    game_over_text.text = ''
    restart_text.text = ''

    for seg in snake_body_entities:
        destroy(seg)
    snake_body_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    create_snake()
    spawn_food()
    update_score()


def is_opposite(d1, d2):
    return (d1.x + d2.x == 0 and d1.y + d2.y == 0 and d1.z + d2.z == 0)


def input(key):
    global snake_direction, next_direction

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if not is_opposite(snake_direction, DOWN):
            next_direction = UP
    elif key in ('down arrow', 's'):
        if not is_opposite(snake_direction, UP):
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if not is_opposite(snake_direction, RIGHT):
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if not is_opposite(snake_direction, LEFT):
            next_direction = RIGHT


def move_snake():
    global snake_direction, next_direction, score, current_speed, food_position

    snake_direction = next_direction

    head_x, head_y = snake_positions[0]
    new_x = head_x + int(snake_direction.x)
    new_y = head_y + int(snake_direction.z)

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail since it will move)
    new_pos = (new_x, new_y)
    if new_pos in snake_positions[:-1]:
        end_game()
        return

    # Move snake
    snake_positions.insert(0, new_pos)

    # Check food
    ate = False
    if new_pos == food_position:
        score += 1
        update_score()
        current_speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)
        ate = True

    if not ate:
        snake_positions.pop()

    # Update visuals
    update_snake_visuals()

    if ate:
        spawn_food()


def update_snake_visuals():
    for i, (gx, gy) in enumerate(snake_positions):
        if i < len(snake_body_entities):
            world_pos = grid_to_world(gx, gy)
            snake_body_entities[i].position = world_pos

            if i == 0:
                snake_body_entities[i].color = color.rgb(0, 200, 0)
                snake_body_entities[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                shade = max(80, 200 - i * 8)
                snake_body_entities[i].color = color.rgb(0, shade, 0)
                snake_body_entities[i].scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)

    # Add new segment if snake grew
    while len(snake_body_entities) < len(snake_positions):
        idx = len(snake_body_entities)
        gx, gy = snake_positions[idx]
        world_pos = grid_to_world(gx, gy)
        shade = max(80, 200 - idx * 8)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=world_pos,
            color=color.rgb(0, shade, 0),
            shader=lit_with_shadows_shader,
            collider='box'
        )
        snake_body_entities.append(seg)


def animate_food():
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.real_time * 3))


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        move_snake()

    animate_food()


# Setup
create_board()
create_snake()
create_ui()
spawn_food()

# Camera setup - angled view
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# Lighting
DirectionalLight(position=(10, 20, -10), shadows=True, direction=Vec3(-0.5, -1, 0.3))
AmbientLight(color=color.rgb(80, 80, 80))

app.run()
