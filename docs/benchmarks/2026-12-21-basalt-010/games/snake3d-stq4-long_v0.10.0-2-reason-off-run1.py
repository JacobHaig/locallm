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
camera.rotation = (45, 0, 0)
camera.fov = 60

Direction = Entity(enabled=False)

# --- Board ---
Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
       position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
       color=color.from_hex('#2d5a27'), texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

# Grid lines
for i in range(GRID_SIZE + 1):
    Entity(model='cube', scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE),
           position=(i * CELL_SIZE - CELL_SIZE / 2, -0.44, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           color=color.from_hex('#1a3a15'))
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.44, i * CELL_SIZE - CELL_SIZE / 2),
           color=color.from_hex('#1a3a15'))

# Walls
wall_color = color.from_hex('#8B4513')
wall_height = 1.0
wall_thickness = 0.3
offset = -CELL_SIZE / 2
end = GRID_SIZE * CELL_SIZE - CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2 - 0.5, offset - wall_thickness / 2),
       color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2 - 0.5, end + wall_thickness / 2),
       color=wall_color)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
       position=(offset - wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
       color=wall_color)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
       position=(end + wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
       color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono-Bold')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono-Bold')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono-Bold')

# --- Game State ---
snake_segments = []
snake_models = []
food = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
game_started = False


def grid_to_world(x, z):
    return (x * CELL_SIZE, 0, z * CELL_SIZE)


def spawn_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        if food:
            destroy(food)
        food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                      position=grid_to_world(pos[0], pos[1]),
                      color=color.red, texture='white_cube')
        food.y = 0.15


def create_snake_segment(x, z, is_head=False):
    if is_head:
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                     position=grid_to_world(x, z),
                     color=color.from_hex('#00cc00'), texture='white_cube')
    else:
        seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                     position=grid_to_world(x, z),
                     color=color.from_hex('#009900'), texture='white_cube')
    seg.y = 0.0
    return seg


def init_game():
    global snake_segments, snake_models, direction, next_direction, score
    global game_over, move_timer, current_speed, food, game_started

    for seg in snake_models:
        if seg:
            destroy(seg)
    if food:
        destroy(food)

    snake_models = []
    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    game_started = True

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        x = start_x - i
        snake_segments.append((x, start_z))
        snake_models.append(create_snake_segment(x, start_z, is_head=(i == 0)))

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    speed_text.text = ''
    spawn_food()


def check_collision(x, z):
    if x < 0 or x >= GRID_SIZE or z < 0 or z >= GRID_SIZE:
        return True
    if (x, z) in snake_segments:
        return True
    return False


def game_step():
    global snake_segments, snake_models, direction, next_direction, score
    global game_over, current_speed, food

    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if check_collision(new_x, new_z):
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if food and new_x == int(round(food.x / CELL_SIZE)) and new_z == int(round(food.z / CELL_SIZE)):
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        ate = True
        spawn_food()

    if not ate:
        snake_segments.pop()

    # Update visuals
    for seg_model in snake_models:
        destroy(seg_model)
    snake_models = []

    for i, (sx, sz) in enumerate(snake_segments):
        is_head = (i == 0)
        seg = create_snake_segment(sx, sz, is_head=is_head)
        if is_head:
            seg.color = color.from_hex('#33ff33')
        else:
            shade = max(0, 153 - i * 3)
            seg.color = color.rgb(0, shade, 0)
        snake_models.append(seg)


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if not game_started:
        if key in ['up', 'w', 'down', 's', 'left', 'a', 'right', 'd']:
            init_game()
            return

    if key in ['up', 'w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ['down', 's']:
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ['left', 'a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ['right', 'd']:
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer

    if game_over or not game_started:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        game_step()


# Start screen
Text(text='3D SNAKE\n\nArrow Keys / WASD to move\n\nPress any direction to start',
     position=(0, 0), scale=2.5, color=color.white, origin=(0, 0),
     font='VeraMono-Bold', name='start_text')

app.run()
