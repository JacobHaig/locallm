from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 2, 0.1, GRID_SIZE * CELL_SIZE + 2),
       y=-0.05, color=color.rgb(34, 85, 34), shader=lit_with_shadows_shader)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50), parent=grid_lines)

wall_mat = color.rgb(80, 80, 80)
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, 0.6, 0.5), position=(0, 0.3, half + 0.25), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, 0.6, 0.5), position=(0, 0.3, -half - 0.25), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, 0.6, GRID_SIZE * CELL_SIZE + 1), position=(half + 0.25, 0.3, 0), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, 0.6, GRID_SIZE * CELL_SIZE + 1), position=(-half - 0.25, 0.3, 0), color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)

snake_segments = []
snake_models = []
food_entity = None
snake_body = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    c = color.lime if is_head else color.green
    s = 0.9 if is_head else 0.85
    e = Entity(model='cube', scale=(s, s, s), position=(wx, s / 2, wz), color=c, shader=lit_with_shadows_shader)
    snake_models.append(e)
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wz = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, 0.5, wz),
                         color=color.red, shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_models, snake_body, direction, pending_direction
    global score, game_over, move_timer, current_speed, food_entity

    for m in snake_models:
        destroy(m)
    if food_entity:
        destroy(food_entity)

    snake_models = []
    snake_body = []
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update(dt):
    global move_timer, direction, pending_direction, score, game_over, current_speed

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return
    move_timer = 0

    direction = pending_direction
    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)
    head_model = create_snake_segment(new_x, new_z, is_head=True)

    if len(snake_models) > 1:
        old_head = snake_models[1]
        old_head.color = color.green
        old_head.scale = (0.85, 0.85, 0.85)

    if (new_x, new_z) == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                           int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        tail = snake_body.pop()
        if snake_models:
            destroy(snake_models.pop())


def input(key):
    global direction, pending_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)


init_game()
app.run()
