from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.08
SPEED_DEC = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0), color=color.color(40, 0.2, 1))
AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

floor = Entity(
    model='cube', scale=(GRID * CELL + 2, 0.1, GRID * CELL + 2),
    y=-0.05, color=color.rgb(34, 85, 34), texture='white_cube',
    texture_scale=(GRID + 2, GRID + 2)
)

wall_mat = color.rgb(60, 60, 60)
wall_h = 0.6
half = GRID * CELL / 2
for wx, wz, sx, sz in [
    (0, half + 0.5, GRID + 2, 1), (0, -half - 0.5, GRID + 2, 1),
    (half + 0.5, 0, 1, GRID + 2), (-half - 0.5, 0, 1, GRID + 2),
]:
    Entity(model='cube', scale=(sx, wall_h, sz), y=wall_h / 2,
           x=wx, z=wz, color=wall_mat)

for i in range(GRID + 1):
    pos = -half + i * CELL
    Entity(model='cube', scale=(0.02, 0.01, GRID * CELL), x=pos, y=0.01,
           z=0, color=color.rgb(50, 100, 50))
    Entity(model='cube', scale=(GRID * CELL, 0.01, 0.02), x=0, y=0.01,
           z=pos, color=color.rgb(50, 100, 50))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    wx = (gx - GRID / 2 + 0.5) * CELL
    wz = (gz - GRID / 2 + 0.5) * CELL
    return wx, wz


def create_snake_segment(gx, gz, head=False):
    wx, wz = grid_to_world(gx, gz)
    if head:
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), x=wx, z=wz, y=0.45,
                   color=color.rgb(0, 200, 50), texture='white_cube')
    else:
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85), x=wx, z=wz, y=0.425,
                   color=color.rgb(0, 160, 50), texture='white_cube')
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), x=wx, z=wz, y=0.35,
                         color=color.red, texture='white_cube')
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_body, direction, next_direction, score
    global game_over, move_timer, current_speed, move_interval, food_entity

    for e in snake_segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = SPEED_START
    move_interval = SPEED_START

    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):
        gx, gz = start_x, start_z - i
        snake_body.append((gx, gz))
        snake_segments.append(create_snake_segment(gx, gz, head=(i == 0)))

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for e in snake_segments:
        e.color = color.rgb(150, 50, 50)
    if food_entity:
        food_entity.color = color.rgb(150, 50, 50)


def update_snake():
    global direction, next_direction, score, move_interval, current_speed

    direction = next_direction
    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID or new_z < 0 or new_z >= GRID:
        end_game()
        return

    new_pos = (new_x, new_z)
    if new_pos in snake_body:
        end_game()
        return

    snake_body.insert(0, new_pos)
    wx, wz = grid_to_world(new_x, new_z)

    head = create_snake_segment(new_x, new_z, head=True)
    snake_segments.insert(0, head)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.rgb(0, 160, 50)

    if new_pos == (int((food_entity.x + GRID * CELL / 2 - CELL / 2) / CELL),
                   int((food_entity.z + GRID * CELL / 2 - CELL / 2) / CELL)):
        score += 10
        score_text.text = f'Score: {score}'
        fx, fz = food_entity.x, food_entity.z
        food_gx = int(round((fx + GRID * CELL / 2 - CELL / 2) / CELL))
        food_gz = int(round((fz + GRID * CELL / 2 - CELL / 2) / CELL))
        tail = snake_body[-1]
        twx, twz = grid_to_world(tail[0], tail[1])
        new_seg = create_snake_segment(tail[0], tail[1])
        snake_body.append(tail)
        snake_segments.append(new_seg)
        spawn_food()

        current_speed = max(SPEED_MIN, current_speed - SPEED_DEC)
        move_interval = current_speed
        speed_text.text = f'Speed: {current_speed:.3f}s'
    else:
        old_tail = snake_body.pop()
        if snake_segments:
            destroy(snake_segments.pop())


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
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
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        update_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
