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

camera.position = (10, 22, 28)
camera.rotation = (42, 0, 0)
camera.fov = 50

Direction = Vec3

DIRECTIONS = {
    'up': Direction(0, 0, -1),
    'down': Direction(0, 0, 1),
    'left': Direction(-1, 0, 0),
    'right': Direction(1, 0, 0),
}

KEY_MAP = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}

Entity.model = Model()
Entity.model.meshes[0].uv = None

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(40, 120, 40),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.color(30, 90, 30),
    )
    v_line = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.color(30, 90, 30),
    )

wall_thickness = 0.3
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.color(200, 80, 80)),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=color.color(200, 80, 80)),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.color(200, 80, 80)),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.color(200, 80, 80)),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=2.5, color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin=(0.5, 0.5),
                    scale=1.5, color=color.yellow, enabled=False)

snake_segments = []
snake_direction = DIRECTIONS['up']
next_direction = DIRECTIONS['up']
snake_head_pos = (0, 0)
food_pos = None
food_entity = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
pending_directions = []


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(position):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(*position),
        color=color.color(30, 180, 80),
    )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_segments_positions())
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_pos),
        color=color.red,
    )
    food_entity.y = 0.4


def snake_segments_positions():
    return [(s.x_pos, s.z_pos) for s in snake_segments]


def init_game():
    global snake_segments, snake_direction, next_direction, snake_head_pos
    global food_entity, food_pos, score, game_over, move_timer, current_speed
    global pending_directions

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    pending_directions = []

    current_speed = BASE_SPEED
    move_timer = 0
    score = 0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    snake_direction = DIRECTIONS['up']
    next_direction = DIRECTIONS['up']

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z + i
        seg = create_snake_segment((start_x, gz))
        seg.x_pos = start_x
        seg.z_pos = gz
        snake_segments.append(seg)

    snake_head_pos = (start_x, start_z)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.red


def input(key):
    global snake_direction, next_direction, pending_directions

    if key == 'r':
        if game_over:
            init_game()
        return

    if game_over:
        return

    if key in KEY_MAP:
        new_dir = KEY_MAP[key]
        if len(pending_directions) < 2:
            if pending_directions:
                last = pending_directions[-1]
            else:
                last = snake_direction
            opposite = {
                DIRECTIONS['up']: DIRECTIONS['down'],
                DIRECTIONS['down']: DIRECTIONS['up'],
                DIRECTIONS['left']: DIRECTIONS['right'],
                DIRECTIONS['right']: DIRECTIONS['left'],
            }
            if DIRECTIONS[new_dir] != last and DIRECTIONS[new_dir] != opposite.get(last):
                pending_directions.append(DIRECTIONS[new_dir])


def update(input):
    global snake_direction, next_direction, snake_head_pos
    global food_pos, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    if pending_directions:
        snake_direction = pending_directions.pop(0)

    head = snake_segments[0]
    new_x = head.x_pos + int(snake_direction.x)
    new_z = head.z_pos + int(snake_direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    body_positions = [(s.x_pos, s.z_pos) for s in snake_segments[:-1]]
    if (new_x, new_z) in body_positions:
        end_game()
        return

    new_seg = create_snake_segment((new_x, new_z))
    new_seg.x_pos = new_x
    new_seg.z_pos = new_z

    snake_segments.insert(0, new_seg)

    if (new_x, new_z) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail)

    for i, seg in enumerate(snake_segments):
        t = i / max(len(snake_segments) - 1, 1)
        seg.color = lerp(color.color(30, 200, 80), color.color(100, 140, 30), t)

    if food_entity:
        food_entity.y = 0.4 + abs(sin(time.time() * 4)) * 0.15
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
