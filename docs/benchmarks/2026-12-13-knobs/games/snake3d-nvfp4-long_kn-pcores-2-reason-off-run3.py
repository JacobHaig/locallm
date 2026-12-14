from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=floor,
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=floor,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

for x, z, sx, sz in [
    (0, half, GRID_SIZE * CELL_SIZE + 0.4, 0.3),
    (0, -half, GRID_SIZE * CELL_SIZE + 0.4, 0.3),
    (half, 0, 0.3, GRID_SIZE * CELL_SIZE + 0.4),
    (-half, 0, 0.3, GRID_SIZE * CELL_SIZE + 0.4),
]:
    Entity(
        model='cube',
        scale=(sx, wall_height, sz),
        position=(x, wall_height / 2, z),
        color=wall_color,
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    origin=(-0.5, 0.5)
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.0,
    color=color.gray,
    origin=(-0.5, 0.5)
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=2.5,
    color=color.red,
    origin=(0.5, 0.5),
    anchor='center'
)

restart_text = Text(
    text='',
    position=(0, -0.08),
    scale=1.5,
    color=color.orange,
    origin=(0.5, 0.5),
    anchor='center'
)

start_text = Text(
    text='Use Arrow Keys or WASD to move',
    position=(0, -0.2),
    scale=1.2,
    color=color.yellow,
    origin=(0.5, 0.5),
    anchor='center'
)

snake_segments = []
snake_material = lit_with_shadows_shader
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_body_entities = []
head_entity = None


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_body_entities, head_entity
    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []
    snake_segments = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gz = start_z
        snake_segments.append((gx, gz))
        wx, wy, wz = grid_to_world(gx, gz)
        if i == 0:
            head_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                position=(wx, wy, wz),
                color=color.rgb(0, 200, 0),
                shader=snake_material
            )
            eye_l = Entity(parent=head_entity, model='sphere', scale=0.2, position=(-0.25, 0.15, 0.35), color=color.black)
            eye_r = Entity(parent=head_entity, model='sphere', scale=0.2, position=(0.25, 0.15, 0.35), color=color.black)
        else:
            shade = max(80, 200 - i * 20)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
                position=(wx, wy - 0.05, wz),
                color=color.rgb(0, shade, 0),
                shader=snake_material
            )
            snake_body_entities.append(e)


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
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, wy, wz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def add_segment():
    last = snake_segments[-1]
    prev = snake_segments[-2]
    dx = last[0] - prev[0]
    dz = last[1] - prev[1]
    new_seg = (last[0] + dx, last[1] + dz)
    snake_segments.append(new_seg)
    wx, wy, wz = grid_to_world(*new_seg)
    shade = max(80, 200 - len(snake_segments) * 5)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
        position=(wx, wy - 0.05, wz),
        color=color.rgb(0, shade, 0),
        shader=snake_material
    )
    snake_body_entities.append(e)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    if head_entity:
        head_entity.color = color.rgb(150, 0, 0)


def restart():
    global direction, next_direction, score, game_over, move_timer, current_speed
    global snake_segments, snake_body_entities, head_entity, food_entity

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''
    start_text.text = 'Use Arrow Keys or WASD to move'

    if food_entity:
        destroy(food_entity)
        food_entity = None

    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction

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


def update(input):
    global direction, next_direction, score, game_over, move_timer, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    wx, wy, wz = grid_to_world(*new_head)
    head_entity.position = (wx, wy, wz)

    angle = 0
    if direction == (1, 0):
        angle = 90
    elif direction == (-1, 0):
        angle = -90
    elif direction == (0, -1):
        angle = 180
    elif direction == (0, 1):
        angle = 0
    head_entity.rotation_y = angle

    ate = False
    if food_entity and new_head == (int((food_entity.position.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                                     int((food_entity.position.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}s'
        add_segment()
        spawn_food()
    else:
        snake_segments.pop()
        if len(snake_body_entities) > len(snake_segments) - 1:
            e = snake_body_entities.pop()
            destroy(e)

    for i, seg in enumerate(snake_segments):
        if i == 0:
            continue
        wx, wy, wz = grid_to_world(*seg)
        if i - 1 < len(snake_body_entities):
            snake_body_entities[i - 1].position = (wx, wy - 0.05, wz)

    if food_entity:
        food_entity.rotation_y += 90 * time.dt / max(current_speed, 0.01)
        food_entity.y = 0.4 + 0.1 * sin(time.time() * 3)


create_snake()
spawn_food()

app.run()
