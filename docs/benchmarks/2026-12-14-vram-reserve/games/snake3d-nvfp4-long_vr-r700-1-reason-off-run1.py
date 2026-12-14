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
camera.rotation = (55, 0, 0)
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
high_score = 0

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.from_hex('#1a3a1a')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white)
high_score_text = Text(text='High Score: 0', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                       scale=1.2, color=color.gray)
speed_text = Text(text='', position=(-0.85, 0.31), origin=(-0.5, 0.5),
                  scale=1.0, color=color.orange)
game_over_text = Text(text='', position=(0, 0.05), origin=(0.5, 0.5),
                      scale=2.5, color=color.red, bold=True)
restart_text = Text(text='', position=(0, -0.1), origin=(0.5, 0.5),
                    scale=1.5, color=color.yellow)
instructions_text = Text(text='Arrow Keys / WASD to move', position=(0, -0.45), origin=(0.5, 0.5),
                         scale=1.0, color=color.light_gray)


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_snake_segment(position, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=position,
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=seg, model='sphere', scale=(0.2, 0.2, 0.2),
                       position=(0.25, 0.2, 0.35), color=color.black)
        eye_r = Entity(parent=seg, model='sphere', scale=(0.2, 0.2, 0.2),
                       position=(-0.25, 0.2, 0.35), color=color.black)
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=position,
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set()
    for seg in snake_segments:
        occupied.add((seg.grid_x, seg.grid_z))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    food_position = Direction(fx, 0, fz)

    if food_entity:
        destroy(food_entity)

    world_pos = grid_to_world(fx, fz)
    world_pos.y = 0.5
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=world_pos,
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.animation_offset = random.random() * 10


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = Direction.right
    next_direction = Direction.right
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        world_pos = grid_to_world(gx, start_z)
        seg = create_snake_segment(world_pos, is_head=(i == 0))
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)

    spawn_food()
    update_ui()
    game_over_text.text = ''
    restart_text.text = ''
    instructions_text.enabled = True


def update_ui():
    global high_score
    score_text.text = f'Score: {score}'
    high_score_text.text = f'High Score: {high_score}'
    speed_level = int((SPEED_START - current_speed) / SPEED_INCREMENT) + 1
    speed_text.text = f'Speed: {speed_level}'


def end_game():
    global game_over, high_score
    game_over = True
    if score > high_score:
        high_score = score
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    instructions_text.enabled = False
    update_ui()


def get_input_direction():
    global next_direction

    head = snake_segments[0]
    current_dir = snake_direction

    if held_keys['up arrow'] or held_keys['w']:
        new_dir = Direction(0, 0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = Direction(0, 0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = Direction(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = Direction(1, 0, 0)
    else:
        return current_dir

    if new_dir == -current_dir:
        return current_dir

    return new_dir


def move_snake():
    global snake_direction, next_direction, score, current_speed

    next_direction = get_input_direction()
    snake_direction = next_direction

    head = snake_segments[0]
    new_gx = head.grid_x + int(snake_direction.x)
    new_gz = head.grid_z + int(snake_direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for i, seg in enumerate(snake_segments):
        if i == len(snake_segments) - 1:
            break
        if seg.grid_x == new_gx and seg.grid_z == new_gz:
            end_game()
            return

    ate = (new_gx == int(food_position.x) and new_gz == int(food_position.z))

    if not ate:
        tail = snake_segments[-1]
        tail_pos = Direction(tail.position)
        for i in range(len(snake_segments) - 1, 0, -1):
            snake_segments[i].position = Direction(snake_segments[i - 1].position)
            snake_segments[i].grid_x = snake_segments[i - 1].grid_x
            snake_segments[i].grid_z = snake_segments[i - 1].grid_z
        snake_segments[0].position = grid_to_world(new_gx, new_gz)
        snake_segments[0].grid_x = new_gx
        snake_segments[0].grid_z = new_gz
    else:
        tail = snake_segments[-1]
        new_seg = create_snake_segment(Direction(tail.position))
        new_seg.grid_x = tail.grid_x
        new_seg.grid_z = tail.grid_z
        snake_segments.append(new_seg)

        snake_segments[0].position = grid_to_world(new_gx, new_gz)
        snake_segments[0].grid_x = new_gx
        snake_segments[0].grid_z = new_gz

        score += 1
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        update_ui()
        spawn_food()


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation.y += time.dt * 90
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


def input(key):
    if key == 'r':
        init_game()


init_game()
app.run()
