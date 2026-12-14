from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.004

Entity.shader = lit_with_shadows_shader

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_mat = color.rgb(28, 72, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.04, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_mat, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.04),
           position=(0, 0.01, pos), color=grid_line_mat, unlit=True)

wall_color = color.rgb(100, 60, 30)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.8, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=1.5,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.lime_green if is_head else color.green,
        collider='box'
    )
    return seg


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.45, wz),
        color=color.red
    )
    food_entity.grid_x = fx
    food_entity.grid_z = fz


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    move_timer = 0

    for i in range(3):
        gz = start_z - i
        seg = create_snake_segment(start_x, gz, is_head=(i == 0))
        seg.grid_x = start_x
        seg.grid_z = gz
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for s in snake_segments:
        s.color = color.rgb(150, 50, 50)


def update():
    global direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0

    direction = next_direction

    head = snake_segments[0]
    new_gx = head.grid_x + direction[0]
    new_gz = head.grid_z + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_gx and seg.grid_z == new_gz:
            end_game()
            return

    ate = False
    if food_entity and new_gx == food_entity.grid_x and new_gz == food_entity.grid_z:
        ate = True

    new_head = create_snake_segment(new_gx, new_gz, is_head=True)
    new_head.grid_x = new_gx
    new_head.grid_z = new_gz

    old_head = snake_segments[0]
    old_head.color = color.green

    snake_segments.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail)

    if food_entity:
        food_entity.y = CELL_SIZE * 0.45 + 0.1 * abs(sin(time.time() * 4))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
