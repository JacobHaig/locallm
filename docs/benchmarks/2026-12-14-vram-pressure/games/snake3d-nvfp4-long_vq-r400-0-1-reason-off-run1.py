from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(100, 100, 120, 255))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.02, 0), color=color.rgb(50, 110, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0.02, pos), color=color.rgb(50, 110, 50))

wall_mat = color.rgb(80, 80, 80)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=4, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=2,
                    color=color.orange, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, 0.4, wz),
                         color=color.red, shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def init_game():
    global snake_body, direction, next_direction, score, game_over, move_timer
    global current_speed, move_interval, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (10, 9), (10, 8)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    move_interval = SPEED_START

    for gx, gz in snake_body:
        wx, wz = grid_to_world(gx, gz)
        seg = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(wx, 0.45, wz),
                     color=color.green, shader=lit_with_shadows_shader)
        snake_segments.append(seg)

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
    for seg in snake_segments:
        seg.color = color.rgb(150, 50, 50)
    if food_entity:
        food_entity.color = color.rgb(150, 50, 50)


def update(dt):
    global direction, next_direction, score, game_over, move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)

    if (new_x, new_z) == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                          int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        snake_body.pop()

    while len(snake_segments) < len(snake_body):
        seg = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(0, 0.45, 0),
                     color=color.green, shader=lit_with_shadows_shader)
        snake_segments.append(seg)

    for i, (gx, gz) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gz)
        snake_segments[i].position = (wx, 0.45, wz)
        if i == 0:
            snake_segments[i].color = color.rgb(0, 200, 0)
            snake_segments[i].scale = (0.9, 0.9, 0.9)
        else:
            shade = max(80, 200 - i * 5)
            snake_segments[i].color = color.rgb(0, shade, 0)
            snake_segments[i].scale = (0.85, 0.85, 0.85)

    if food_entity:
        food_entity.rotation_y += 90 * dt / move_interval if move_interval > 0 else 0
        food_entity.y = 0.4 + 0.1 * abs(sin(time.real_time * 3))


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


init_game()
app.run()
