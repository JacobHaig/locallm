from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(offset, 0.01, 0), color=color.hex('3a7a33'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, offset), color=color.hex('3a7a33'))

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.hex('8b4513')
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake():
    global snake_segments, snake_body, direction, next_direction, score, game_over, current_speed
    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    snake_body.clear()

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''

    head_color = color.hex('00cc44')
    body_color = color.hex('009933')

    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_y)
        if i == 0:
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                         position=pos, color=head_color, shader=lit_with_shadows_shader)
        else:
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                         position=pos, color=body_color, shader=lit_with_shadows_shader)
        snake_segments.append(seg)
        snake_body.append((gx, start_y))

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    fx, fy = random.choice(free_cells)
    pos = grid_to_world(fx, fy)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(pos[0], 0.5, pos[2]), color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.food_pos = (fx, fy)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def input(key):
    global direction, next_direction, game_over, paused

    if key == 'r':
        create_snake()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global move_timer, direction, next_direction, score, game_over, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_y = snake_body[-1]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_y))
    new_pos = grid_to_world(new_x, new_y)

    ate = False
    if food_entity and (new_x, new_y) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'

    head_color = color.hex('00cc44')
    body_color = color.hex('009933')
    tail_color = color.hex('006622')

    new_head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                      position=new_pos, color=head_color, shader=lit_with_shadows_shader)
    snake_segments.append(new_head)

    if len(snake_segments) > 1:
        old_head = snake_segments[-2]
        old_head.color = body_color

    if not ate:
        old_tail = snake_segments[0]
        old_tail.color = tail_color
        destroy(old_tail)
        snake_segments.pop(0)
        snake_body.pop(0)
    else:
        if len(snake_segments) > 1:
            snake_segments[-2].color = body_color
        spawn_food()


create_snake()
app.run()
