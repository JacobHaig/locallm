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
window.color = color.rgb(20, 20, 40)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera_position = (0, 28, 22)
camera_rotation = (50, 0, 0)

Direction = Vec3
DIR_UP = Vec3(0, 0, -1)
DIR_DOWN = Vec3(0, 0, 1)
DIR_LEFT = Vec3(-1, 0, 0)
DIR_RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    DIR_UP: DIR_DOWN,
    DIR_DOWN: DIR_UP,
    DIR_LEFT: DIR_RIGHT,
    DIR_RIGHT: DIR_LEFT,
}

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(30, 80, 30), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 110, 50), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 110, 50), parent=grid_lines)

wall_color = color.rgb(100, 100, 120)
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
       position=(0, wall_height / 2 - 0.5, -half - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
       position=(0, wall_height / 2 - 0.5, half + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
       position=(-half - 0.25, wall_height / 2 - 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
       position=(half + 0.25, wall_height / 2 - 0.5, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray,
                  font='VeraMono.ttf')

snake_segments = []
food_entity = None
snake_body = []
snake_head = None

direction = DIR_RIGHT
next_direction = DIR_RIGHT
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def create_snake():
    global snake_segments, snake_body, snake_head, direction, next_direction

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    snake_segments = [
        (start_x, start_z),
        (start_x - 1, start_z),
        (start_x - 2, start_z),
    ]
    direction = DIR_RIGHT
    next_direction = DIR_RIGHT

    snake_head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                        color=color.rgb(0, 200, 0), position=grid_to_world(*snake_segments[0]))

    eye_l = Entity(model='sphere', scale=0.15, color=color.black, parent=snake_head,
                   position=(0.2, 0.15, -0.35))
    eye_r = Entity(model='sphere', scale=0.15, color=color.black, parent=snake_head,
                   position=(-0.2, 0.15, -0.35))

    snake_body = []
    for i in range(1, len(snake_segments)):
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                     color=color.lerp(color.rgb(0, 180, 0), color.rgb(0, 120, 0),
                                      i / max(len(snake_segments) - 1, 1)),
                     position=grid_to_world(*snake_segments[i]))
        snake_body.append(seg)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    pos = random.choice(free_cells)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         color=color.rgb(255, 50, 50), position=grid_to_world(*pos))
    food_entity.rotation_y = 45

    food_pos = pos


def update_snake_colors():
    total = len(snake_segments)
    for i, seg in enumerate(snake_body):
        t = i / max(total - 1, 1)
        seg.color = color.lerp(color.rgb(0, 180, 0), color.rgb(0, 80, 0), t)


def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    if snake_head:
        snake_head.color = color.rgb(200, 0, 0)


def restart():
    global score, game_over, current_speed, game_over_text, move_timer

    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    if food_entity:
        destroy(food_entity)
        food_entity = None

    for seg in snake_body:
        destroy(seg)
    if snake_head:
        destroy(snake_head)

    snake_body = []
    snake_head = None
    snake_segments = []

    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if next_direction != DIR_DOWN:
            next_direction = DIR_UP
    elif key in ('down arrow', 's'):
        if next_direction != DIR_UP:
            next_direction = DIR_DOWN
    elif key in ('left arrow', 'a'):
        if next_direction != DIR_RIGHT:
            next_direction = DIR_LEFT
    elif key in ('right arrow', 'd'):
        if next_direction != DIR_LEFT:
            next_direction = DIR_RIGHT


def update(input):
    global direction, next_direction, score, game_over, move_timer, current_speed, food_pos

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + int(direction.x)
    new_z = head_z + int(direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if food_entity and (new_x, new_z) == food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()
        ate = True

    if not ate:
        snake_segments.pop()

    snake_head.position = grid_to_world(*snake_segments[0])

    while len(snake_body) < len(snake_segments) - 1:
        idx = len(snake_body)
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                     color=color.rgb(0, 150, 0))
        snake_body.append(seg)

    while len(snake_body) > len(snake_segments) - 1:
        seg = snake_body.pop()
        destroy(seg)

    for i, seg in enumerate(snake_body):
        seg.position = grid_to_world(*snake_segments[i + 1])

    update_snake_colors()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt / current_speed if current_speed > 0 else 0


create_snake()
spawn_food()

app.run()
