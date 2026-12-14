from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
Direction = Vec3

snake_segments = []
snake_direction = Direction.right
next_direction = Direction.right
food_entity = None
food_position = Direction(0, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
score_text = None
game_over_text = None
restart_text = None
ground = None
walls = []
snake_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader

def create_board():
    global ground, walls
    ground = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.from_hex('#2d5a27'),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    for x in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
        Entity(
            model='cube',
            scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
            position=(x * CELL_SIZE, 0.01, 0),
            color=color.from_hex('#3a7a33'),
            unlit=True
        )
    for z in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
            position=(0, 0.01, z * CELL_SIZE),
            color=color.from_hex('#3a7a33'),
            unlit=True
        )
    wall_color = color.from_hex('#8B4513')
    half = GRID_SIZE // 2
    wall_h = 0.5
    wall_positions = [
        ((0, wall_h / 2, -half * CELL_SIZE), (GRID_SIZE * CELL_SIZE + 0.5, wall_h, 0.25)),
        ((0, wall_h / 2, half * CELL_SIZE), (GRID_SIZE * CELL_SIZE + 0.5, wall_h, 0.25)),
        ((-half * CELL_SIZE, wall_h / 2, 0), (0.25, wall_h, GRID_SIZE * CELL_SIZE + 0.5)),
        ((half * CELL_SIZE, wall_h / 2, 0), (0.25, wall_h, GRID_SIZE * CELL_SIZE + 0.5)),
    ]
    for pos, scale in wall_positions:
        w = Entity(
            model='cube',
            position=pos,
            scale=scale,
            color=wall_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        walls.append(w)

def grid_to_world(gx, gz):
    offset = (GRID_SIZE - 1) / 2.0
    return Direction(gx * CELL_SIZE - offset * CELL_SIZE, 0.5, gz * CELL_SIZE - offset * CELL_SIZE)

def world_to_grid(entity):
    offset = (GRID_SIZE - 1) / 2.0
    gx = round(entity.x / CELL_SIZE + offset)
    gz = round(entity.z / CELL_SIZE + offset)
    return gx, gz

def is_valid_cell(gx, gz):
    return 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE

def get_occupied_cells():
    cells = set()
    for seg in snake_segments:
        gx, gz = world_to_grid(seg)
        cells.add((gx, gz))
    return cells

def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
    occupied = get_occupied_cells()
    free_cells = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free_cells.append((gx, gz))
    if not free_cells:
        end_game()
        return
    gx, gz = random.choice(free_cells)
    food_position = Direction(gx, gz)
    pos = grid_to_world(gx, gz)
    food_entity = Entity(
        model='cube',
        position=(pos.x, 0.5, pos.z),
        scale=(0.8, 0.8, 0.8),
        color=color.red,
        shader=lit_with_shadows_shader
    )

def create_snake():
    global snake_segments, snake_direction, next_direction
    snake_segments = []
    start_gx = GRID_SIZE // 2
    start_gz = GRID_SIZE // 2
    for i in range(3):
        gx = start_gx - i
        pos = grid_to_world(gx, start_gz)
        seg = Entity(
            model='cube',
            position=(pos.x, 0.5, pos.z),
            scale=(0.9, 0.9, 0.9),
            color=color.lime if i == 0 else color.green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
    snake_direction = Direction.right
    next_direction = Direction.right

def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )

def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.1),
        origin=(0, 0),
        scale=4,
        color=color.red
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        origin=(0, 0),
        scale=2,
        color=color.white
    )

def restart_game():
    global score, game_over, game_over_text, restart_text, current_speed, move_timer
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
    create_snake()
    spawn_food()
    update_score_text()

def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return
    if key in ('up arrow', 'w'):
        if next_direction != Direction.down:
            next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if next_direction != Direction.up:
            next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if next_direction != Direction.right:
            next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if next_direction != Direction.left:
            next_direction = Direction.right

def move_snake():
    global snake_direction, next_direction, score, current_speed, food_position

    snake_direction = next_direction

    head = snake_segments[0]
    head_gx, head_gz = world_to_grid(head)

    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    if not is_valid_cell(new_gx, new_gz):
        end_game()
        return

    new_pos = grid_to_world(new_gx, new_gz)

    occupied = get_occupied_cells()
    tail_gx, tail_gz = world_to_grid(snake_segments[-1])
    eating = (new_gx == int(food_position.x) and new_gz == int(food_position.z))

    if not eating:
        occupied.discard((tail_gx, tail_gz))

    if (new_gx, new_gz) in occupied:
        end_game()
        return

    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        snake_segments[i].position = prev.position
        snake_segments[i].color = color.lerp(color.green, color.dark_green, i / len(snake_segments))

    head.position = (new_pos.x, 0.5, new_pos.z)
    head.color = color.cyan

    if eating:
        score += 1
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        update_score_text()

        tail = snake_segments[-1]
        tail_gx, tail_gz = world_to_grid(tail)
        new_tail_gx = tail_gx - int(snake_direction.x)
        new_tail_gz = tail_gz - int(snake_direction.z)
        tail_pos = grid_to_world(new_tail_gx, new_tail_gz)
        tail.position = (tail_pos.x, 0.5, tail_pos.z)

        new_seg = Entity(
            model='cube',
            position=(tail_pos.x, 0.5, tail_pos.z),
            scale=(0.9, 0.9, 0.9),
            color=color.dark_green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(new_seg)

        spawn_food()

def update(input):
    global move_timer, game_over
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()
    if food_entity:
        food_entity.rotation.y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time() * 3))

create_board()
create_snake()
spawn_food()
update_score_text()

app.run()
