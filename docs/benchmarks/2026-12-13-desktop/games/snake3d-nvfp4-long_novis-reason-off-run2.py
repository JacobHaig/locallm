from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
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

Direction = Vec3
UP = Vec3(0, 1, 0)

snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = Vec3(0, 0, 0)
food_entity = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0
snake_entities = []
board_entity = None
wall_entities = []
score_text = None
game_over_text = None
restart_text = None
direction_locked = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def world_to_grid(entity):
    gx = int(entity.x / CELL_SIZE + GRID_SIZE / 2)
    gz = int(entity.z / CELL_SIZE + GRID_SIZE / 2)
    return gx, gz


def create_board():
    board = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, 0, 0),
        color=color.rgb(34, 120, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    for i in range(GRID_SIZE + 1):
        offset = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
            position=(0, 0.06, offset),
            color=color.rgb(28, 100, 28),
            unlit=True
        )
        Entity(
            model='cube',
            scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
            position=(offset, 0.06, 0),
            color=color.rgb(28, 100, 28),
            unlit=True
        )
    return board


def create_walls():
    wall_color = color.rgb(80, 80, 80)
    wall_height = 1.0
    half = GRID_SIZE * CELL_SIZE / 2
    positions_scales = [
        ((0, wall_height / 2, half + 0.25), (GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5)),
        ((0, wall_height / 2, -half - 0.25), (GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5)),
        ((half + 0.25, wall_height / 2, 0), (0.5, wall_height, GRID_SIZE * CELL_SIZE + 1)),
        ((-half - 0.25, wall_height / 2, 0), (0.5, wall_height, GRID_SIZE * CELL_SIZE + 1)),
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
        wall_entities.append(w)


def create_snake_segment(position, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            position=position,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader,
            collider='box'
        )
    else:
        seg = Entity(
            model='cube',
            position=position,
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader,
            collider='box'
        )
    return seg


def create_food():
    global food_entity, food_position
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

    fx, fz = random.choice(free_cells)
    food_position = Vec3(fx, 0, fz)
    world_pos = grid_to_world(fx, fz)

    if food_entity:
        destroy(food_entity)

    food_entity = Entity(
        model='cube',
        position=(world_pos.x, 0.6, world_pos.z),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


def create_ui():
    global score_text, game_over_text, restart_text
    score_text = Text(
        text='Score: 0',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white,
        background=True
    )
    game_over_text = Text(
        text='',
        position=(0, 0.05),
        origin=(0, 0),
        scale=3,
        color=color.red,
        background=True
    )
    restart_text = Text(
        text='',
        position=(0, -0.1),
        origin=(0, 0),
        scale=1.5,
        color=color.yellow,
        background=True
    )


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to Restart'


def restart_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, current_speed, move_timer, direction_locked
    global game_over_text, restart_text

    for seg in snake_entities:
        destroy(seg)
    snake_entities.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    direction_locked = False
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    game_over_text.text = ''
    restart_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))

    for i, (gx, gz) in enumerate(snake_segments):
        wp = grid_to_world(gx, gz)
        seg = create_snake_segment(wp, is_head=(i == 0))
        snake_entities.append(seg)

    create_food()
    score_text.text = f'Score: {score}'


def get_input_direction():
    global next_direction, direction_locked

    if direction_locked:
        return

    new_dir = None
    if held_keys['up arrow'] or held_keys['w']:
        new_dir = Vec3(0, 0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = Vec3(0, 0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = Vec3(1, 0, 0)

    if new_dir:
        if new_dir.x == -snake_direction.x and new_dir.z == -snake_direction.z:
            return
        next_direction = new_dir
        direction_locked = True


def move_snake():
    global snake_segments, snake_direction, next_direction
    global score, current_speed, direction_locked

    snake_direction = next_direction
    direction_locked = False

    head_gx, head_gz = snake_segments[0]
    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_gx, new_gz)

    if new_pos in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_pos)

    ate = False
    if new_pos == (int(food_position.x), int(food_position.z)):
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        create_food()

    if not ate:
        snake_segments.pop()

    for i, seg in enumerate(snake_entities):
        gx, gz = snake_segments[i]
        wp = grid_to_world(gx, gz)
        seg.x = wp.x
        seg.y = 0.5
        seg.z = wp.z

        if i == 0:
            seg.color = color.rgb(0, 200, 0)
            seg.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
        else:
            shade = max(80, 160 - i * 3)
            seg.color = color.rgb(0, shade, 0)
            seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)


def update(input):
    global move_timer

    if game_over:
        if held_keys['r']:
            restart_game()
        return

    get_input_direction()

    move_timer += time.dt
    interval = 1.0 / current_speed

    if move_timer >= interval:
        move_timer -= interval
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.6 + 0.1 * abs(sin(time.time() * 3))


def input(key):
    if game_over and key == 'r':
        restart_game()


create_board()
create_walls()
create_ui()
restart_game()

app.run()
