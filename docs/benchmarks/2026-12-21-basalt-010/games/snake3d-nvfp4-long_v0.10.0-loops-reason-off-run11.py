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
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), origin=(0.5, 0.5),
                      scale=3, color=color.red, font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.1), origin=(0.5, 0.5),
                    scale=1.8, color=color.yellow, font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.light_gray, font='VeraMono.ttf')

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(model='sphere', scale=0.15, color=color.black,
                       parent=seg, position=(-0.2, 0.15, 0.35))
        eye_r = Entity(model='sphere', scale=0.15, color=color.black,
                       parent=seg, position=(0.2, 0.15, 0.35))
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity
    occupied = set((gx, gz) for gx, gz in snake_body)
    free_cells = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free_cells.append((gx, gz))
    if free_cells:
        fx, fz = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=grid_to_world(fx, fz),
            color=color.from_hex('#ff3333'),
            shader=lit_with_shadows_shader
        )
        food_entity.y = 0.5
        food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_body, direction, next_direction
    global score, game_over, move_timer, current_speed, move_interval
    global food_entity

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z - i
        snake_body.append((start_x, gz))
        seg = create_snake_segment(start_x, gz, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    update_score()
    game_over_text.text = ''
    restart_text.text = ''
    speed_text.text = ''


def update_score():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.3f}s'


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    if (gx, gz) in snake_body:
        return True
    return False


def game_over_screen():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        if game_over:
            init_game()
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


def update(input):
    global direction, next_direction, score, move_timer, move_interval
    global current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if check_collision(new_x, new_z):
        game_over_screen()
        return

    ate_food = False
    if food_entity:
        food_pos = food_entity.position
        food_gx = int(food_pos.x / CELL_SIZE + GRID_SIZE / 2)
        food_gz = int(food_pos.z / CELL_SIZE + GRID_SIZE / 2)
        if new_x == food_gx and new_z == food_gz:
            ate_food = True

    if not ate_food:
        old_seg = snake_body.pop(0)
        destroy(snake_segments[0])
        snake_segments.pop(0)

    snake_body.append((new_x, new_z))
    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.append(new_seg)

    if len(snake_segments) > 1:
        old_head = snake_segments[-2]
        old_head.color = color.from_hex('#009933')
        for child in old_head.children:
            destroy(child)

    if ate_food:
        score += 10
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        update_score()
        spawn_food()


init_game()
app.run()
