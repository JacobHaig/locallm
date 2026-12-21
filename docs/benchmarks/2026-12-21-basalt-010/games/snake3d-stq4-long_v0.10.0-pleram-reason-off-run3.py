from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_DECREASE = 0.003

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.5, 0),
    color=color.rgb(34, 85, 34),
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.49, 0), color=color.rgb(50, 120, 50), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
           position=(0, -0.49, pos), color=color.rgb(50, 120, 50), parent=grid_lines)

wall_color = color.rgb(100, 100, 100)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
                    position=(0, wall_height / 2 - 0.5, half + 0.1), color=wall_color))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
                    position=(0, wall_height / 2 - 0.5, -half - 0.1), color=wall_color))
walls.append(Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
                    position=(half + 0.1, wall_height / 2 - 0.5, 0), color=wall_color))
walls.append(Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
                    position=(-half - 0.1, wall_height / 2 - 0.5, 0), color=wall_color))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin='center',
                      enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
food_entity = None
snake_body = []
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
    return (x, 0, z)


def create_snake():
    global snake_segments, snake_body, direction, next_direction, occupied
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    snake_body = []
    occupied = set()
    direction = (0, 1)
    next_direction = (0, 1)

    for i in range(3):
        gx = start_x
        gz = start_z - i
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=grid_to_world(gx, gz), color=color.rgb(0, 200, 0))
        snake_segments.append(seg)
        occupied.add((gx, gz))


def spawn_food():
    global food_entity, occupied
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=grid_to_world(fx, fz), color=color.rgb(255, 50, 50))
    food_entity.y = 0.1


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global score, game_over, current_speed, move_timer
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    if food_entity:
        destroy(food_entity)
        food_entity = None
    for seg in snake_segments:
        destroy(seg)
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction
    if game_over:
        if key == 'r':
            restart()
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
    global direction, next_direction, score, game_over, move_timer, current_speed, occupied

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[-1]
    hx = int((head.x / CELL_SIZE) + GRID_SIZE / 2)
    hz = int((head.z / CELL_SIZE) + GRID_SIZE / 2)

    new_hx = hx + direction[0]
    new_hz = hz + direction[1]

    if new_hx < 0 or new_hx >= GRID_SIZE or new_hz < 0 or new_hz >= GRID_SIZE:
        end_game()
        return

    if (new_hx, new_hz) in occupied:
        end_game()
        return

    ate = False
    if food_entity:
        fx = int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2)
        fz = int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2)
        if new_hx == fx and new_hz == fz:
            ate = True

    if not ate:
        tail = snake_segments[0]
        tx = int((tail.x / CELL_SIZE) + GRID_SIZE / 2)
        tz = int((tail.z / CELL_SIZE) + GRID_SIZE / 2)
        occupied.discard((tx, tz))
        destroy(tail)
        snake_segments.pop(0)

    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=grid_to_world(new_hx, new_hz), color=color.rgb(0, 200, 0))
    snake_segments.append(new_seg)
    occupied.add((new_hx, new_hz))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_DECREASE)
        spawn_food()

    for i, seg in enumerate(snake_segments):
        if i == len(snake_segments) - 1:
            seg.color = color.rgb(0, 255, 0)
        else:
            shade = max(0, 200 - i * 5)
            seg.color = color.rgb(0, shade, 0)


create_snake()
spawn_food()

app.run()
