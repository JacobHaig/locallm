from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.06

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader
Entity.default_scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE + 2, 0.5, GRID_SIZE * CELL_SIZE + 2),
    color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader,
    collider=None
)

checker_size = 1.0
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wz = (z - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            Entity(
                model='cube',
                position=(wx, -0.24, wz),
                scale=(checker_size * 0.98, 0.02, checker_size * 0.98),
                color=color.hex('3a7a32'),
                shader=lit_with_shadows_shader,
                collider=None
            )

wall_color = color.hex('8B4513')
wall_height = 1.2
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2 - 0.5, half + 0.5), (GRID_SIZE * CELL_SIZE + 2, wall_height, 1)),
    ((0, wall_height / 2 - 0.5, -half - 0.5), (GRID_SIZE * CELL_SIZE + 2, wall_height, 1)),
    ((half + 0.5, wall_height / 2 - 0.5, 0), (1, wall_height, GRID_SIZE * CELL_SIZE + 2)),
    ((-half - 0.5, wall_height / 2 - 0.5, 0), (1, wall_height, GRID_SIZE * CELL_SIZE + 2)),
]

for pos, sc in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=sc,
        color=wall_color,
        shader=lit_with_shadows_shader,
        collider=None
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    background=True
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.yellow,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=3,
    color=color.red,
    anchor='center',
    background=True,
    visible=False
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    scale=2,
    color=color.white,
    anchor='center',
    background=True,
    visible=False
)

snake_segments = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
grow_pending = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.25, wz)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        seg = Entity(
            position=grid_to_world(gx, gz),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            color=color.hex('00cc44'),
            shader=lit_with_shadows_shader
        )
    else:
        seg = Entity(
            position=grid_to_world(gx, gz),
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            color=color.hex('00aa33'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        fx, fz = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            position=grid_to_world(fx, fz),
            scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        food_entity.x = fx
        food_entity.z = fz
        food_entity.y = 0.55


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, grow_pending, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    grow_pending = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        seg.x = gx
        seg.z = start_z
        snake_segments.append(seg)

    spawn_food()

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.visible = False
    restart_text.visible = False


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    for seg in snake_segments:
        if seg.x == gx and seg.z == gz:
            return True
    return False


def move_snake():
    global direction, next_direction, score, game_over, current_speed, grow_pending

    direction = next_direction

    head = snake_segments[0]
    dx, dz = direction
    new_gx = head.x + dx
    new_gz = head.z + dz

    if check_collision(new_gx, new_gz):
        game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.text = 'Press R to restart'
        restart_text.visible = True
        return

    new_head = create_snake_segment(new_gx, new_gz, is_head=True)
    new_head.x = new_gx
    new_head.z = new_gz

    old_head_color = snake_segments[0].color
    snake_segments[0].color = color.hex('00aa33')

    snake_segments.insert(0, new_head)

    ate = False
    if food_entity and new_gx == food_entity.x and new_gz == food_entity.z:
        ate = True
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()

    if not ate:
        tail = snake_segments.pop()
        destroy(tail)
    else:
        speed_text.text = f'Length: {len(snake_segments)}'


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
        food_entity.y = 0.55 + 0.1 * abs(sin(time.time() * 3))


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


init_game()
app.run()
