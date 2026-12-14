from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

snake_segments = []
snake_direction = Direction.right
next_direction = Direction.right
food_entity = None
food_position = Vec3(0, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None
ground = None
walls = []
snake_material = None
snake_head_material = None
food_material = None

def create_material(color, emissive=None):
    mat = StandardMaterial()
    mat.color = color
    if emissive:
        mat.emissive = emissive
    return mat

def init_game():
    global snake_segments, snake_direction, next_direction, food_entity
    global score, game_over, move_timer, current_speed
    global score_text, game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

    snake_direction = Direction.right
    next_direction = Direction.right
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        pos = Vec3(start_x - i, 0.5, start_z)
        seg = Entity(
            model='cube',
            position=pos,
            scale=(0.9, 0.9, 0.9),
            color=color.green,
            shader=lit_with_shadows_shader,
            parent=scene
        )
        snake_segments.append(seg)

    update_score_text()
    spawn_food()

def grid_to_world(gx, gz):
    offset = GRID_SIZE / 2.0
    return Vec3(gx - offset + 0.5, 0.5, gz - offset + 0.5)

def world_to_grid(entity):
    offset = GRID_SIZE / 2.0
    gx = int(entity.x + offset - 0.5)
    gz = int(entity.z + offset - 0.5)
    return gx, gz

def get_occupied_positions():
    occupied = set()
    for seg in snake_segments:
        gx, gz = world_to_grid(seg)
        occupied.add((gx, gz))
    return occupied

def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)

    occupied = get_occupied_positions()
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    food_position = Vec3(fx, 0.5, fz)
    world_pos = grid_to_world(fx, fz)

    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(0.8, 0.8, 0.8),
        color=color.red,
        shader=lit_with_shadows_shader,
        parent=scene
    )

def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white,
        parent=camera.ui
    )

def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        scale=2.5,
        color=color.red,
        origin=(0, 0),
        parent=camera.ui
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        scale=1.5,
        color=color.white,
        origin=(0, 0),
        parent=camera.ui
    )

def move_snake():
    global snake_direction, next_direction, score, current_speed

    snake_direction = next_direction

    head = snake_segments[-1]
    gx, gz = world_to_grid(head)

    new_gx = gx + int(snake_direction.x)
    new_gz = gz + int(snake_direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    new_world = grid_to_world(new_gx, new_gz)

    for seg in snake_segments:
        sgx, sgz = world_to_grid(seg)
        if sgx == new_gx and sgz == new_gz:
            end_game()
            return

    ate = False
    if new_gx == int(food_position.x) and new_gz == int(food_position.z):
        ate = True

    if not ate:
        tail = snake_segments[0]
        snake_segments.pop(0)
        tail.position = new_world
        snake_segments.append(tail)
    else:
        new_seg = Entity(
            model='cube',
            position=new_world,
            scale=(0.9, 0.9, 0.9),
            color=color.green,
            shader=lit_with_shadows_shader,
            parent=scene
        )
        snake_segments.append(new_seg)
        score += 1
        update_score_text()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    for i, seg in enumerate(snake_segments):
        if i == len(snake_segments) - 1:
            seg.color = color.light_green
        else:
            seg.color = color.green

def build_board():
    global ground, walls

    ground = Entity(
        model='cube',
        position=(0, -0.05, 0),
        scale=(GRID_SIZE, 0.1, GRID_SIZE),
        color=color.rgb(40, 80, 40),
        shader=lit_with_shadows_shader
    )

    wall_color = color.rgb(100, 100, 100)
    wall_height = 0.6
    wall_thickness = 0.3
    offset = GRID_SIZE / 2.0

    wall_positions = [
        ((0, wall_height / 2, offset + wall_thickness / 2), (GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -offset - wall_thickness / 2), (GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((offset + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE)),
        ((-offset - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE)),
    ]

    for pos, scale in wall_positions:
        w = Entity(
            model='cube',
            position=pos,
            scale=scale,
            color=wall_color,
            shader=lit_with_shadows_shader
        )
        walls.append(w)

    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x + z) % 2 == 0:
                world_pos = grid_to_world(x, z)
                Entity(
                    model='cube',
                    position=(world_pos.x, 0.01, world_pos.z),
                    scale=(0.95, 0.02, 0.95),
                    color=color.rgb(50, 100, 50),
                    shader=lit_with_shadows_shader
                )

def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction.down:
            next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if snake_direction != Direction.up:
            next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction.right:
            next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction.left:
            next_direction = Direction.right

def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 3)) * 0.2

build_board()
init_game()

app.run()
