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

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity(enabled=False)

ground = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    texture_scale=(GRID_SIZE, GRID_SIZE),
    collider='box'
)

grid_lines = Entity(parent=ground)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 140, 50), parent=grid_lines)
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 140, 50), parent=grid_lines)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.25),
       position=(0, wall_height / 2, half + 0.125), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.25),
       position=(0, wall_height / 2, -half - 0.125), color=wall_color)
Entity(model='cube', scale=(0.25, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
       position=(half + 0.125, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.25, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
       position=(-half - 0.125, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.white, origin=(0.5, 0.5), enabled=False)

snake_segments = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake():
    global snake_segments, occupied
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        pos = grid_to_world(start_x, gz)
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                     position=pos, color=color.lime if i == 0 else color.green)
        snake_segments.append({'grid': (start_x, gz), 'entity': seg})
        occupied.add((start_x, gz))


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
    pos = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(pos[0], 0.35, pos[2]), color=color.red)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global snake_segments, food_entity, direction, next_direction, score
    global game_over, move_timer, current_speed, occupied

    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    food_entity = None
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    occupied = set()

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart()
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


def update():
    global direction, next_direction, score, game_over, move_timer, current_speed, occupied

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_gx = head['grid'][0] + direction[0]
    new_gz = head['grid'][1] + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    if (new_gx, new_gz) in occupied:
        end_game()
        return

    ate = False
    if food_entity and new_gx == int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5) and \
       new_gz == int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5):
        ate = True

    if not ate:
        tail = snake_segments[-1]
        occupied.discard(tail['grid'])
        destroy(tail['entity'])
        snake_segments.pop()

    pos = grid_to_world(new_gx, new_gz)
    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                     position=pos, color=color.lime)
    snake_segments.insert(0, {'grid': (new_gx, new_gz), 'entity': new_seg})
    occupied.add((new_gx, new_gz))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg['entity'].color = color.lime
        else:
            seg['entity'].color = color.green


create_snake()
spawn_food()

app.run()
