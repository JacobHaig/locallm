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
floor_entity = None
wall_entities = []
score_text = None
game_over_text = None
restart_text = None

def grid_to_world(gx, gz):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2.0
    return Vec3(gx * CELL_SIZE - offset, 0.5, gz * CELL_SIZE - offset)

def world_to_grid(pos):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2.0
    gx = round((pos.x + offset) / CELL_SIZE)
    gz = round((pos.z + offset) / CELL_SIZE)
    return gx, gz

def create_board():
    global floor_entity
    board_size = GRID_SIZE * CELL_SIZE
    floor_entity = Entity(
        model='cube',
        scale=(board_size, 0.1, board_size),
        y=0,
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2.0
    half = board_size / 2.0
    wall_thickness = 0.3
    wall_height = 1.0
    wall_color = color.rgb(60, 60, 60)

    walls_data = [
        ((0, wall_height / 2, half + wall_thickness / 2), (board_size + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (board_size + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, board_size)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, board_size)),
    ]
    for pos, sc in walls_data:
        w = Entity(
            model='cube',
            position=pos,
            scale=sc,
            color=wall_color,
            shader=lit_with_shadows_shader,
            receive_shadows=True
        )
        wall_entities.append(w)

    grid_color = color.rgb(50, 100, 50)
    for i in range(GRID_SIZE + 1):
        x = -half + i * CELL_SIZE
        Entity(
            model='cube',
            position=(x, 0.06, 0),
            scale=(0.03, 0.02, board_size),
            color=grid_color,
            unlit=True
        )
        Entity(
            model='cube',
            position=(0, 0.06, x),
            scale=(board_size, 0.02, 0.03),
            color=grid_color,
            unlit=True
        )

def create_snake():
    global snake_segments, snake_body_entities, snake_head_entity, snake_direction, next_direction
    snake_segments = []
    snake_body_entities = []
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    for i in range(3):
        gx = start_x - i
        world_pos = grid_to_world(gx, start_z)
        snake_segments.append((gx, start_z))
        if i == 0:
            e = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 200, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            snake_head_entity = e
        else:
            e = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            snake_body_entities.append(e)

def create_food():
    global food_entity, food_position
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
    food_position = Vec3(fx, fz)
    world_pos = grid_to_world(fx, fz)
    world_pos = Vec3(world_pos.x, 0.5, world_pos.z)

    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader,
        collider='box'
    )

def create_ui():
    global score_text, game_over_text, restart_text
    score_text = Text(
        text=f'Score: 0',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white,
        font='Consolas'
    )
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        origin=(0, 0),
        scale=3,
        color=color.red,
        font='Consolas',
        visible=False
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        origin=(0, 0),
        scale=1.5,
        color=color.yellow,
        font='Consolas',
        visible=False
    )

def update_score():
    global score_text
    score_text.text = f'Score: {score}'

def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.visible = True
    restart_text.visible = True
    if snake_head_entity:
        snake_head_entity.color = color.rgb(150, 0, 0)

def restart_game():
    global score, game_over, current_speed, move_timer
    global game_over_text, restart_text, snake_direction, next_direction

    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities.clear()

    if snake_head_entity:
        destroy(snake_head_entity)
        snake_head_entity = None

    if food_entity:
        destroy(food_entity)
        food_entity = None

    game_over_text.visible = False
    restart_text.visible = False

    create_snake()
    create_food()
    update_score()

def input(key):
    global snake_direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)

def move_snake():
    global snake_direction, next_direction, score, current_speed, game_over

    snake_direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + int(snake_direction.x)
    new_z = head_z + int(snake_direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_z)

    if new_pos in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_pos)

    world_pos = grid_to_world(new_x, new_z)
    snake_head_entity.position = world_pos

    if new_pos == (int(food_position.x), int(food_position.z)):
        score += 1
        update_score()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)

        tail = snake_segments[-1]
        tail_world = grid_to_world(tail[0], tail[1])
        new_seg = Entity(
            model='cube',
            position=tail_world,
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader,
            collider='box'
        )
        snake_body_entities.append(new_seg)

        create_food()
    else:
        removed = snake_segments.pop()
        if snake_body_entities:
            old_tail = snake_body_entities.pop()
            destroy(old_tail)

        for i, seg in enumerate(snake_segments):
            if i == 0:
                continue
            wp = grid_to_world(seg[0], seg[1])
            if i <= len(snake_body_entities):
                snake_body_entities[i - 1].position = wp

def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time * 3))

def camera_setup():
    Camera.position = (0, 22, -18)
    Camera.rotation = (50, 0, 0)
    Camera.fov = 50

def sky_setup():
    Sky(color=(0.1, 0.1, 0.2))

def lighting_setup():
    DirectionalLight(
        position=(10, 20, -10),
        rotation=(50, -30, 0),
        shadows=True,
        color=color.rgba(1, 0.95, 0.8, 0.8),
        direction=Vec3(0, -1, 0.5).normalized()
    )
    Entity(
        model='cube',
        position=(0, 30, 0),
        scale=(0.1, 0.1, 0.1),
        color=color.white,
        unlit=True
    )

create_board()
create_snake()
create_food()
create_ui()
camera_setup()
sky_setup()
lighting_setup()

app.run()
