from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(40, 80, 40),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        parent=board,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        x=pos,
        y=0.01,
        color=color.rgb(60, 120, 60)
    )
    Entity(
        parent=board,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        z=pos,
        y=0.01,
        color=color.rgb(60, 120, 60)
    )

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            wx = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (j - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            Entity(
                parent=board,
                model='cube',
                scale=(CELL_SIZE * 0.98, 0.05, CELL_SIZE * 0.98),
                position=(wx, 0.02, wz),
                color=color.rgb(50, 100, 50)
            )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    {'pos': (0, wall_height / 2, half + wall_thickness / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)},
    {'pos': (0, wall_height / 2, -half - wall_thickness / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)},
    {'pos': (half + wall_thickness / 2, wall_height / 2, 0), 'scale': (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)},
    {'pos': (-half - wall_thickness / 2, wall_height / 2, 0), 'scale': (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)},
]

for w in walls:
    Entity(
        model='cube',
        position=w['pos'],
        scale=w['scale'],
        color=color.rgb(100, 60, 40),
        shader=lit_with_shadows_shader,
        collider='box'
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    font='Consolas'
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.0,
    color=color.rgb(180, 180, 200),
    font='Consolas'
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    origin=(0, 0),
    scale=2.5,
    color=color.red,
    font='Consolas',
    enabled=False
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    origin=(0, 0),
    scale=1.5,
    color=color.yellow,
    font='Consolas',
    enabled=False
)

snake_segments = []
snake_material = lit_with_shadows_shader
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
move_interval = INITIAL_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            position=(wx, 0.5, wz),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.rgb(0, 200, 50),
            shader=snake_material,
            collider='box'
        )
        eye_l = Entity(parent=seg, model='sphere', position=(-0.2, 0.2, 0.35), scale=0.2, color=color.white)
        eye_r = Entity(parent=seg, model='sphere', position=(0.2, 0.2, 0.35), scale=0.2, color=color.white)
        pupil_l = Entity(parent=eye_l, model='sphere', position=(0, 0, 0.08), scale=0.5, color=color.black)
        pupil_r = Entity(parent=eye_r, model='sphere', position=(0, 0, 0.08), scale=0.5, color=color.black)
    else:
        seg = Entity(
            model='cube',
            position=(wx, 0.4, wz),
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            color=color.rgb(0, 160, 50),
            shader=snake_material,
            collider='box'
        )
    return seg


def create_food(gx, gz):
    wx, wz = grid_to_world(gx, gz)
    food = Entity(
        model='cube',
        position=(wx, 0.5, wz),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 40, 40),
        shader=snake_material,
        rotation=(0, 0, 0)
    )
    return food


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        fx, fz = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = create_food(fx, fz)


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z - i
        seg = create_snake_segment(start_x, gz, is_head=(i == 0))
        seg.grid_x = start_x
        seg.grid_z = gz
        snake_segments.append(seg)

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED
    move_interval = INITIAL_SPEED

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    for seg in snake_segments:
        if seg.grid_x == gx and seg.grid_z == gz:
            return True
    return False


def game_over_screen():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def update_move(dt):
    global direction, next_direction, score, move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += dt
    if move_timer < move_interval:
        return

    move_timer = 0

    direction = next_direction

    head = snake_segments[0]
    dx, dz = direction
    new_gx = head.grid_x + dx
    new_gz = head.grid_z + dz

    if check_collision(new_gx, new_gz):
        game_over_screen()
        return

    ate = False
    if food_entity and new_gx == food_entity.grid_x and new_gz == food_entity.grid_z:
        ate = True

    old_tail = snake_segments[-1]
    new_head = create_snake_segment(new_gx, new_gz, is_head=True)
    new_head.grid_x = new_gx
    new_head.grid_z = new_gz

    old_head = snake_segments[0]
    old_head.color = color.rgb(0, 160, 50)
    old_head.y = 0.4
    old_head.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)
    for child in list(old_head.children):
        destroy(child)

    snake_segments.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()

        current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_segments)}'
    else:
        destroy(old_tail)
        snake_segments.pop()


def animate_food():
    global food_entity
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


def animate_snake():
    if not game_over and snake_segments:
        head = snake_segments[0]
        head.y = 0.5 + 0.05 * sin(time.time() * 5)


def input(key):
    global direction, next_direction

    if game_over:
        if key == 'r':
            init_game()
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


def update():
    update_move(time.dt)
    animate_food()
    animate_snake()


init_game()
app.run()
