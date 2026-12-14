from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity(parent=camera, ui=True, position=(-0.85, 0.45), text='Direction: UP', scale=1.2, color=color.white)
ScoreText = Entity(parent=camera, ui=True, position=(-0.85, 0.38), text='Score: 0', scale=1.2, color=color.white)
SpeedText = Entity(parent=camera, ui=True, position=(-0.85, 0.31), text='Speed: 1', scale=1.2, color=color.white)
GameOverText = Text(text='GAME OVER\n\nPress R to restart', origin=(0, 0), scale=2.5, color=color.red,
                    parent=camera, ui=True, enabled=False)

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h = Entity(model='cube', position=(pos, 0.01, 0), scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE), color=color.rgb(50, 140, 50))
    v = Entity(model='cube', position=(0, 0.01, pos), scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05), color=color.rgb(50, 140, 50))

wall_color = color.rgb(100, 70, 40)
wall_h = 1.0
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', position=(0, wall_h / 2, half + 0.5), scale=(GRID_SIZE * CELL_SIZE + 2, wall_h, 1), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_h / 2, -half - 0.5), scale=(GRID_SIZE * CELL_SIZE + 2, wall_h, 1), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half + 0.5, wall_h / 2, 0), scale=(1, wall_h, GRID_SIZE * CELL_SIZE + 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half - 0.5, wall_h / 2, 0), scale=(1, wall_h, GRID_SIZE * CELL_SIZE + 2), color=wall_color, shader=lit_with_shadows_shader),
]

snake_segments = []
food = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1
dir_names = {(0, 1): 'UP', (0, -1): 'DOWN', (1, 0): 'RIGHT', (-1, 0): 'LEFT'}


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake_segment(gx, gz, is_head=False):
    wx, wy, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', position=(wx, wy, wz), scale=(0.9, 0.9, 0.9),
                     color=color.rgb(0, 200, 0), shader=lit_with_shadows_shader)
    else:
        seg = Entity(model='cube', position=(wx, wy, wz), scale=(0.85, 0.85, 0.85),
                     color=color.rgb(0, 160, 0), shader=lit_with_shadows_shader)
    return seg


def spawn_food():
    global food
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        return
    fx, fz = random.choice(free_cells)
    if food:
        destroy(food)
    wx, wy, wz = grid_to_world(fx, fz)
    food = Entity(model='cube', position=(wx, 0.6, wz), scale=(0.7, 0.7, 0.7),
                  color=color.red, shader=lit_with_shadows_shader)
    food.rotation_y = 45


def init_game():
    global snake_segments, snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level, food

    for seg in snake_segments:
        destroy(seg)
    if food:
        destroy(food)

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        snake_body.append((start_x, gz))
        seg = create_snake_segment(start_x, gz, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    update_ui()
    GameOverText.enabled = False


def update_ui():
    ScoreText.text = f'Score: {score}'
    SpeedText.text = f'Speed: {speed_level}'
    Direction.text = f'Direction: {dir_names.get(direction, "?")}'


def move_snake():
    global snake_segments, snake_body, direction, next_direction, score, game_over
    global current_speed, speed_level, food

    direction = next_direction
    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        game_over = True
        GameOverText.enabled = True
        return

    if (new_x, new_z) in snake_body:
        game_over = True
        GameOverText.enabled = True
        return

    ate = (new_x == food.x / CELL_SIZE + GRID_SIZE // 2 - 0.5 or
           abs(food.position.x - grid_to_world(new_x, new_z)[0]) < 0.1 and
           abs(food.position.z - grid_to_world(new_x, new_z)[2]) < 0.1)

    snake_body.insert(0, (new_x, new_z))
    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.rgb(0, 160, 0)
        old_head.scale = (0.85, 0.85, 0.85)

    if ate:
        score += 10
        speed_level = score // 50 + 1
        current_speed = max(MIN_SPEED, BASE_SPEED - speed_level * SPEED_INCREMENT)
        spawn_food()
    else:
        old_seg = snake_segments.pop()
        destroy(old_seg)

    update_ui()


def input(key):
    global direction, next_direction, game_over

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
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food and not game_over:
        food.rotation_y += 90 * time.dt
        food.y = 0.6 + 0.15 * sin(time.time() * 3)


init_game()
app.run()
