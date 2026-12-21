from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Vec3

snake_segments = []
snake_direction = Direction(1, 0, 0)
next_direction = Direction(1, 0, 0)
food_pos = None
food_entity = None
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
grid_lines = []


def create_ground():
    g = Entity(
        model='plane',
        scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.5, 0),
        color=color.from_hex('#2d5a27'),
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE)
    )
    return g


def create_grid_lines():
    lines = []
    half = GRID_SIZE * CELL_SIZE / 2
    for i in range(GRID_SIZE + 1):
        pos = -half + i * CELL_SIZE
        e = Entity(
            model='cube',
            position=(pos, 0.01, 0),
            scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
            color=color.from_hex('#3a7a33')
        )
        lines.append(e)
        e = Entity(
            model='cube',
            position=(0, 0.01, pos),
            scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
            color=color.from_hex('#3a7a33')
        )
        lines.append(e)
    return lines


def create_walls():
    walls = []
    half = GRID_SIZE * CELL_SIZE / 2
    wall_height = 0.8
    wall_thickness = 0.3
    wall_color = color.from_hex('#8B4513')

    positions = [
        ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ]

    for pos, scl in positions:
        w = Entity(
            model='cube',
            position=pos,
            scale=scl,
            color=wall_color
        )
        walls.append(w)
    return walls


def grid_to_world(gx, gz):
    half = GRID_SIZE * CELL_SIZE / 2
    wx = -half + gx * CELL_SIZE + CELL_SIZE / 2
    wz = -half + gz * CELL_SIZE + CELL_SIZE / 2
    return (wx, 0.5, wz)


def world_to_grid(wx, wz):
    half = GRID_SIZE * CELL_SIZE / 2
    gx = int((wx + half) / CELL_SIZE)
    gz = int((wz + half) / CELL_SIZE)
    return gx, gz


def is_valid_cell(gx, gz):
    return 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE


def get_random_free_cell():
    occupied = set((s['gx'], s['gz']) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        return random.choice(free_cells)
    return None


def spawn_food():
    global food_entity, food_pos
    cell = get_random_free_cell()
    if cell is None:
        return
    food_pos = cell
    wx, wy, wz = grid_to_world(cell[0], cell[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=(wx, 0.5, wz),
        scale=(0.7, 0.7, 0.7),
        color=color.red
    )


def create_snake():
    global snake_segments, snake_direction, next_direction
    snake_segments = []
    snake_direction = Direction(1, 0, 0)
    next_direction = Direction(1, 0, 0)

    start_gx = GRID_SIZE // 2
    start_gz = GRID_SIZE // 2

    for i in range(3):
        gx = start_gx - i
        gz = start_gz
        wx, wy, wz = grid_to_world(gx, gz)
        seg_color = color.lime if i == 0 else color.from_hex('#00aa00')
        entity = Entity(
            model='cube',
            position=(wx, 0.5, wz),
            scale=(0.85, 0.85, 0.85),
            color=seg_color
        )
        snake_segments.append({
            'gx': gx,
            'gz': gz,
            'entity': entity
        })


def add_segment():
    last = snake_segments[-1]
    prev = snake_segments[-2] if len(snake_segments) >= 2 else last
    dx = last['gx'] - prev['gx']
    dz = last['gz'] - prev['gz']
    new_gx = last['gx'] + dx
    new_gz = last['gz'] + dz

    if not is_valid_cell(new_gx, new_gz):
        new_gx = last['gx']
        new_gz = last['gz']

    wx, wy, wz = grid_to_world(new_gx, new_gz)
    entity = Entity(
        model='cube',
        position=(wx, 0.5, wz),
        scale=(0.85, 0.85, 0.85),
        color=color.from_hex('#00aa00')
    )
    snake_segments.append({
        'gx': new_gx,
        'gz': new_gz,
        'entity': entity
    })


def move_snake():
    global snake_direction, next_direction, food_pos, score, game_over, current_speed

    snake_direction = next_direction

    head = snake_segments[0]
    new_gx = head['gx'] + snake_direction.x
    new_gz = head['gz'] + snake_direction.z

    if not is_valid_cell(new_gx, new_gz):
        trigger_game_over()
        return

    for i in range(1, len(snake_segments)):
        if snake_segments[i]['gx'] == new_gx and snake_segments[i]['gz'] == new_gz:
            trigger_game_over()
            return

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i]['gx'] = snake_segments[i - 1]['gx']
        snake_segments[i]['gz'] = snake_segments[i - 1]['gz']
        wx, wy, wz = grid_to_world(snake_segments[i]['gx'], snake_segments[i]['gz'])
        snake_segments[i]['entity'].position = (wx, 0.5, wz)

    snake_segments[0]['gx'] = new_gx
    snake_segments[0]['gz'] = new_gz
    wx, wy, wz = grid_to_world(new_gx, new_gz)
    snake_segments[0]['entity'].position = (wx, 0.5, wz)

    if food_pos and new_gx == food_pos[0] and new_gz == food_pos[1]:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        add_segment()
        spawn_food()


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg['entity'].color = color.from_hex('#ff0000')


def restart_game():
    global score, game_over, current_speed, food_entity, food_pos
    global move_timer

    game_over = False
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    for seg in snake_segments:
        destroy(seg['entity'])
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None
    food_pos = None

    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction(0, 0, -1):
            next_direction = Direction(0, 0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != Direction(0, 0, 1):
            next_direction = Direction(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction(1, 0, 0):
            next_direction = Direction(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction(-1, 0, 0):
            next_direction = Direction(1, 0, 0)


def update(input_dt):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation.y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


ground = create_ground()
grid_lines = create_grid_lines()
walls = create_walls()

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white
)

game_over_text = Text(
    text='GAME OVER',
    position=(0, 0.05),
    scale=3,
    color=color.red,
    origin=(0, 0),
    enabled=False
)

restart_text = Text(
    text='Press R to restart',
    position=(0, -0.1),
    scale=1.5,
    color=color.white,
    origin=(0, 0),
    enabled=False
)

create_snake()
spawn_food()

app.run()
