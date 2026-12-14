from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(0, 200, 0)
snake_body_color = color.rgb(0, 160, 0)
food_color = color.rgb(220, 40, 40)

Entity.default_shader = lit_with_shadows_shader

Direction = Vec3
UP = Vec3(0, 1, 0)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    texture_scale=(GRID_SIZE, GRID_SIZE),
    texture='white_cube'
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.rgb(50, 140, 50),
        parent=floor
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.rgb(50, 140, 50),
        parent=floor
    )

half = GRID_SIZE * CELL_SIZE / 2
wall_height = 0.8
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color),
]

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)

snake_segments = []
snake_entities = []
food_entity = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0
occupied = set()

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    origin=(0, 0),
    scale=2.5,
    color=color.red,
    font='Consolas'
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    origin=(0, 0),
    scale=1.8,
    color=color.yellow,
    font='Consolas'
)

instructions_text = Text(
    text='Arrow Keys / WASD to move',
    position=(-0.85, -0.45),
    scale=1.2,
    color=color.rgba(255, 255, 255, 180),
    font='Consolas'
)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def create_snake_segment(gx, gz, is_head=False):
    col = snake_head_color if is_head else snake_body_color
    sc = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        scale=(sc, sc, sc),
        position=grid_to_world(gx, gz),
        color=col
    )
    if is_head:
        eye_l = Entity(model='sphere', scale=0.15, color=color.black, parent=e,
                       position=(-0.25, 0.2, 0.35))
        eye_r = Entity(model='sphere', scale=0.15, color=color.black, parent=e,
                       position=(0.25, 0.2, 0.35))
    return e


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz),
        color=food_color
    )
    food_entity.grid_pos = (fx, fz)


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, current_speed, move_timer, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    occupied = set()
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))
        e = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global direction, next_direction, score, game_over, current_speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0.0
    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + int(direction.x)
    new_z = head_z + int(direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.grid_pos:
        ate = True

    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        old = snake_segments.pop()
        occupied.discard(old)

    for i, e in enumerate(snake_entities):
        gx, gz = snake_segments[i]
        e.position = grid_to_world(gx, gz)

    while len(snake_entities) < len(snake_segments):
        e = create_snake_segment(snake_segments[-1][0], snake_segments[-1][1], is_head=False)
        snake_entities.append(e)

    if food_entity:
        food_entity.y = 0.5 + abs(sin(time.real_time * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
