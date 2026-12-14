from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.004

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a32')
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a32')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + 0.25), (GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5)),
    ((0, wall_height / 2, -half - 0.25), (GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5)),
    ((half + 0.25, wall_height / 2, 0), (0.5, wall_height, GRID_SIZE * CELL_SIZE + 1)),
    ((-half - 0.25, wall_height / 2, 0), (0.5, wall_height, GRID_SIZE * CELL_SIZE + 1)),
]

for pos, sc in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=sc,
        color=wall_color,
        shader=lit_with_shadows_shader,
        collider='box'
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.0,
    color=color.gray,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=2.5,
    color=color.red,
    origin=(0, 0),
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    scale=1.5,
    color=color.yellow,
    origin=(0, 0),
    background=True
)

start_center = GRID_SIZE // 2
snake_segments = []
snake_meshes = []
food_entity = None
direction = (1, 0)
pending_direction = (1, 0)
occupied = set()
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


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
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=(wx, 0.4, wz),
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.animation_anim = None


def add_segment(gx, gz):
    wx, wz = grid_to_world(gx, gz)
    seg = Entity(
        model='cube',
        position=(wx, 0.4, wz),
        scale=(0.9, 0.8, 0.9),
        color=color.green,
        shader=lit_with_shadows_shader
    )
    snake_segments.append(seg)
    snake_meshes.append(seg)
    occupied.add((gx, gz))


def init_game():
    global snake_segments, snake_meshes, food_entity, direction, pending_direction
    global occupied, score, game_over, move_timer, current_speed, move_interval

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_meshes = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    occupied = set()
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED

    game_over_text.text = ''
    restart_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        add_segment(gx, start_z)

    score_text.text = 'Score: 0'
    speed_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update():
    global direction, pending_direction, score, game_over, move_timer
    global current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0

    direction = pending_direction

    head = snake_segments[-1]
    hx = int(round((head.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5))
    hz = int(round((head.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5))

    nx = hx + direction[0]
    nz = hz + direction[1]

    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    if (nx, nz) in occupied:
        end_game()
        return

    ate = False
    if food_entity:
        fw = int(round((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5))
        fzw = int(round((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5))
        if nx == fw and nz == fzw:
            ate = True

    if not ate:
        tail = snake_segments[0]
        occupied.discard((
            int(round((tail.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)),
            int(round((tail.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5))
        ))
        destroy(tail)
        snake_segments.pop(0)
        if snake_meshes:
            snake_meshes.pop(0)

    add_segment(nx, nz)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()

    for i, seg in enumerate(snake_segments):
        ratio = i / max(len(snake_segments) - 1, 1)
        if i == len(snake_segments) - 1:
            seg.color = color.lerp(color.green, color.light_green, 0.5)
        else:
            seg.color = color.lerp(color.green, color.dark_green, ratio)


def input(key):
    global pending_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)


init_game()
app.run()
