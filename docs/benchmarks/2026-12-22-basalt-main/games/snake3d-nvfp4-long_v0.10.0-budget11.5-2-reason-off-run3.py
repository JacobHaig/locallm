from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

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
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas', background=True)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas', background=True)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas', background=True)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food = None
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
game_started = False

start_text = Text(text='Press any arrow key or WASD to start', position=(0, 0), scale=2,
                  color=color.white, origin=(0, 0), font='Consolas', background=True)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(start_x, gz),
            color=color.lime if i == 0 else color.green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)


def spawn_food():
    global food, food_position
    if food:
        destroy(food)
    occupied = set()
    for seg in snake_segments:
        wx, wy, wz = seg.position
        gx = int(round(wx / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        gz = int(round(wz / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        occupied.add((gx, gz))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    food = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food.y = 0.5


def get_snake_grid_pos():
    head = snake_segments[0]
    wx, wy, wz = head.position
    gx = int(round(wx / CELL_SIZE + GRID_SIZE // 2 - 0.5))
    gz = int(round(wz / CELL_SIZE + GRID_SIZE // 2 - 0.5))
    return (gx, gz)


def end_game():
    global game_over, game_started
    game_over = True
    game_started = False
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'


def restart_game():
    global snake_segments, snake_direction, next_direction, food, food_position
    global score, game_over, move_timer, current_speed, game_started

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    game_started = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    start_text.enabled = True

    create_snake()
    spawn_food()


def move_snake():
    global snake_direction, next_direction, score, current_speed, game_started

    if not game_started:
        return

    snake_direction = next_direction

    head = snake_segments[0]
    hx, hy, hz = head.position
    dx, dz = snake_direction
    new_gx = int(round(hx / CELL_SIZE + GRID_SIZE // 2 - 0.5)) + dx
    new_gz = int(round(hz / CELL_SIZE + GRID_SIZE // 2 - 0.5)) + dz

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    new_pos = grid_to_world(new_gx, new_gz)

    for i, seg in enumerate(snake_segments):
        if i < len(snake_segments) - 1:
            sx, sy, sz = seg.position
            sgx = int(round(sx / CELL_SIZE + GRID_SIZE // 2 - 0.5))
            sgz = int(round(sz / CELL_SIZE + GRID_SIZE // 2 - 0.5))
            if sgx == new_gx and sgz == new_gz:
                end_game()
                return

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].position = snake_segments[i - 1].position

    snake_segments[0].position = new_pos

    if food and food_position == (new_gx, new_gz):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.1f}'

        last_seg = snake_segments[-1]
        lx, ly, lz = last_seg.position
        lgx = int(round(lx / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        lgz = int(round(lz / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(lgx, lgz),
            color=color.green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(new_seg)

        spawn_food()


def input(key):
    global snake_direction, next_direction, game_started

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key == 'r':
        restart_game()
        return

    dir_map = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }

    if key in dir_map:
        new_dir = dir_map[key]
        opposite = (-snake_direction[0], -snake_direction[1])
        if new_dir != opposite:
            next_direction = new_dir
            if not game_started:
                game_started = True
                start_text.enabled = False


def update(input):
    global move_timer

    if game_over or not game_started:
        return

    move_timer += time.dt
    interval = 1.0 / current_speed

    while move_timer >= interval:
        move_timer -= interval
        move_snake()
        if game_over:
            break

    if food and not game_over:
        food.rotation_y += 90 * time.dt
        food.y = 0.5 + 0.1 * abs(sin(time.time * 3))


create_snake()
spawn_food()

app.run()
