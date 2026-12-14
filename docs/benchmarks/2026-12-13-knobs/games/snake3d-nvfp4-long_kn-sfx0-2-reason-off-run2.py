from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0), color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    grid_lines.append(Entity(
        model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.from_hex('#3a7a32')
    ))
    grid_lines.append(Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos), color=color.from_hex('#3a7a32')
    ))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin='center', enabled=False)

food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.red,
                     shader=lit_with_shadows_shader)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
snake_body = []
food_pos = (0, 0)
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                   color=color.from_hex('#00cc44'), position=grid_to_world(gx, gz),
                   shader=lit_with_shadows_shader)
    else:
        e = Entity(model='cube', scale=(0.75, 0.75, 0.75),
                   color=color.from_hex('#009933'), position=grid_to_world(gx, gz),
                   shader=lit_with_shadows_shader)
    return e


def spawn_food():
    global food_pos, food_entity
    occupied = set(snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if free:
        food_pos = random.choice(free)
        food_entity.position = grid_to_world(*food_pos)
        food_entity.enabled = True
    else:
        food_entity.enabled = False


def init_game():
    global snake_segments, snake_direction, next_direction, snake_body
    global score, game_over, current_speed, move_timer, food_pos, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        snake_body.append((start_x, gz))
        seg = create_snake_segment(start_x, gz, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    food_entity.enabled = True


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global snake_direction, next_direction, snake_body, snake_segments
    global score, game_over, current_speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    snake_body.insert(0, (new_x, new_z))
    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.from_hex('#009933')
        old_head.scale = (0.75, 0.75, 0.75)

    if not ate:
        snake_body.pop()
        old_tail = snake_segments.pop()
        destroy(old_tail)
    else:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)


init_game()
app.run()
