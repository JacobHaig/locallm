from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.color = color.rgb(30, 30, 30)
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, 18)
camera.rotation = (50, 0, 0)
camera.fov = 50

board = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               position=(0, -0.05, 0),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.rgb(34, 85, 34),
               collider='box')

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2, 0.01, 0)
    line = Entity(model='plane', scale=(0.03, 1, GRID_SIZE),
                  position=pos, color=color.rgb(50, 110, 50))
    grid_lines.append(line)
    pos2 = (0, 0.01, i - GRID_SIZE / 2)
    line2 = Entity(model='plane', scale=(GRID_SIZE, 1, 0.03),
                   position=pos2, color=color.rgb(50, 110, 50))
    grid_lines.append(line2)

wall_color = color.rgb(100, 60, 30)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE + wall_thickness, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE + wall_thickness, wall_height, wall_thickness),
           position=(0, wall_height / 2, half), color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness),
           position=(-half, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness),
           position=(half, wall_height / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_material = color.rgb(0, 200, 0)
head_material = color.rgb(0, 255, 80)
food_entity = None
food_position = None

direction = (1, 0)
next_direction = (1, 0)
move_timer = 0
current_speed = BASE_SPEED
score = 0
game_over = False
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2) + CELL_SIZE / 2
    wz = (gz - GRID_SIZE / 2) + CELL_SIZE / 2
    return (wx, 0.5, wz)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gz = start_z
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                     position=grid_to_world(gx, gz),
                     color=snake_material)
        snake_segments.append({'entity': seg, 'grid': (gx, gz)})


def create_food():
    global food_entity, food_position
    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wy, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                         position=(wx, wy, wz),
                         color=color.rgb(255, 50, 50))
    food_entity.rotation_y = 45


def spawn_food():
    create_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    for seg in snake_segments:
        seg['entity'].color = color.rgb(150, 0, 0)


def restart():
    global snake_segments, direction, next_direction, move_timer
    global current_speed, score, game_over, food_entity, food_position

    for seg in snake_segments:
        destroy(seg['entity'])
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    move_timer = 0
    current_speed = BASE_SPEED
    score = 0
    game_over = False
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    create_snake()
    spawn_food()


def get_input_direction():
    global direction, next_direction

    if held_keys['up'] or held_keys['w']:
        candidate = (0, -1)
    elif held_keys['down'] or held_keys['s']:
        candidate = (0, 1)
    elif held_keys['left'] or held_keys['a']:
        candidate = (-1, 0)
    elif held_keys['right'] or held_keys['d']:
        candidate = (1, 0)
    else:
        return

    opposite = (-direction[0], -direction[1])
    if candidate != opposite:
        next_direction = candidate


def move_snake():
    global direction, next_direction, score, current_speed, game_over

    direction = next_direction
    head = snake_segments[0]
    new_gx = head['grid'][0] + direction[0]
    new_gz = head['grid'][1] + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    new_grid = (new_gx, new_gz)

    for seg in snake_segments:
        if seg['grid'] == new_grid:
            end_game()
            return

    ate = (new_grid == food_position)

    if not ate:
        tail = snake_segments.pop()
        destroy(tail['entity'])

    new_head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=grid_to_world(new_gx, new_gz),
                      color=head_material)
    snake_segments.insert(0, {'entity': new_head, 'grid': new_grid})

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg['entity'].color = head_material
        else:
            shade = max(0, 200 - i * 5)
            seg['entity'].color = color.rgb(0, shade, 0)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1.0/current_speed:.1f} steps/s'
        spawn_food()


def update():
    global move_timer, game_over

    if game_over:
        if held_keys['r']:
            restart()
        return

    get_input_direction()

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.15 * sin(time.time() * 3)


create_snake()
spawn_food()

app.run()
