from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

lit_shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_shader
)

grid_line_parent = Entity()
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a33'),
        parent=grid_line_parent
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a33'),
        parent=grid_line_parent
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, sc in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=sc,
        color=color.from_hex('#8B4513'),
        shader=lit_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.0,
    color=color.gray
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=2.5,
    color=color.red,
    origin=(0, 0),
    anchor_v='center',
    anchor_h='center'
)

instructions_text = Text(
    text='Arrow Keys / WASD to move',
    position=(-0.85, -0.45),
    scale=1.0,
    color=color.light_gray
)

snake_body = []
snake_head = None
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake():
    global snake_body, snake_head, direction, next_direction, score, game_over, current_speed
    global move_timer, food_entity

    for e in snake_body:
        destroy(e)
    snake_body = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x
        gz = start_z - i
        pos = grid_to_world(gx, gz)
        if i == 0:
            snake_head = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.from_hex('#00cc44'),
                shader=lit_shader
            )
            snake_body.insert(0, snake_head)
        else:
            seg = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.from_hex('#009933'),
                shader=lit_shader
            )
            snake_body.insert(0, seg)

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    instructions_text.enabled = True

    spawn_food()


def get_occupied_cells():
    occupied = set()
    for seg in snake_body:
        wx, wy, wz = seg.position
        gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gz = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        occupied.add((gx, gz))
    return occupied


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None

    occupied = get_occupied_cells()
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        return

    fx, fz = random.choice(free_cells)
    pos = grid_to_world(fx, fz)
    food_entity = Entity(
        model='cube',
        position=(pos[0], 0.6, pos[2]),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.red,
        shader=lit_shader
    )
    food_entity.rotation_y = 45


def check_food_collision():
    global score, food_entity
    if food_entity is None:
        return

    head_pos = snake_head.position
    food_pos = food_entity.position

    dist = abs(head_pos.x - food_pos.x) + abs(head_pos.z - food_pos.z)
    if dist < CELL_SIZE * 0.5:
        score += 1
        score_text.text = f'Score: {score}'

        global current_speed
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1.0/current_speed:.1f} moves/s'

        last_seg = snake_body[-1]
        new_seg = Entity(
            model='cube',
            position=last_seg.position,
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=color.from_hex('#009933'),
            shader=lit_shader
        )
        snake_body.append(new_seg)

        spawn_food()


def check_wall_collision():
    head_pos = snake_head.position
    half_grid = GRID_SIZE * CELL_SIZE / 2
    if (head_pos.x < -half_grid + 0.01 or head_pos.x > half_grid - 0.01 or
            head_pos.z < -half_grid + 0.01 or head_pos.z > half_grid - 0.01):
        return True
    return False


def check_self_collision():
    head_pos = snake_head.position
    for seg in snake_body[1:]:
        dist = abs(head_pos.x - seg.position.x) + abs(head_pos.z - seg.position.z)
        if dist < CELL_SIZE * 0.3:
            return True
    return False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    snake_head.color = color.red
    instructions_text.enabled = False


def move_snake():
    global direction, next_direction

    direction = next_direction
    dx, dz = direction

    head_pos = snake_head.position
    new_x = head_pos.x + dx * CELL_SIZE
    new_z = head_pos.z + dz * CELL_SIZE

    for i in range(len(snake_body) - 1, 0, -1):
        snake_body[i].position = snake_body[i - 1].position

    snake_body[0].position = (new_x, 0.5, new_z)

    if check_wall_collision():
        end_game()
        return

    if check_self_collision():
        end_game()
        return

    check_food_collision()


def update(input):
    global move_timer, direction, next_direction, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.6 + 0.1 * abs(sin(time.time() * 3))


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        create_snake()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


create_snake()
app.run()
