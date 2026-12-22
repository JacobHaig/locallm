from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.model = 'model'
Entity.shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)

snake_body = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_position = (0, 0)
score = 0
game_over = False
move_timer = 0
base_speed = 0.2
min_speed = 0.07
speed_decrease = 0.005
snake_meshes = []
food_entity = None
game_started = True

def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5 * CELL_SIZE, wz)

def create_board():
    floor = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=FLOOR_COLOR,
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE)
    )
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='cube', scale=(0.05, 0.05, GRID_SIZE * CELL_SIZE),
               position=(pos, 0.02, 0), color=color.rgb(50, 130, 50))
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.05),
               position=(0, 0.02, pos), color=color.rgb(50, 130, 50))

    wall_height = 1.0
    half = GRID_SIZE * CELL_SIZE / 2
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=WALL_COLOR)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=WALL_COLOR)
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=WALL_COLOR)
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=WALL_COLOR)

def create_snake_segment(gx, gy, is_head=False):
    wx, wy, wz = grid_to_world(gx, gy)
    c = SNAKE_HEAD_COLOR if is_head else SNAKE_COLOR
    s = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        scale=(s, s, s),
        position=(wx, wy, wz),
        color=c
    )
    return e

def spawn_food():
    global food_position, food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    food_position = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(food_position[0], food_position[1])
    food_entity = Entity(
        model='cube',
        scale=(0.8, 0.8, 0.8),
        position=(wx, wy, wz),
        color=FOOD_COLOR
    )

def init_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, snake_meshes, food_entity, game_started

    for m in snake_meshes:
        destroy(m)
    snake_meshes = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_body.append((start_x - i, start_y))

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    game_started = True

    for i, seg in enumerate(snake_body):
        e = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_meshes.append(e)

    spawn_food()
    update_score_text()
    if game_over_text:
        game_over_text.enabled = False
    if restart_text:
        restart_text.enabled = False

def update_score_text():
    score_text.text = f'Score: {score}'

def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True
    restart_text.enabled = True

def get_current_speed():
    s = base_speed - score * speed_decrease
    return max(s, min_speed)

def move_snake():
    global snake_body, snake_direction, next_direction, score, food_position

    snake_direction = next_direction
    head = snake_body[0]
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)

    if new_head == food_position:
        score += 1
        update_score_text()
        spawn_food()
    else:
        snake_body.pop()

    for i, m in enumerate(snake_meshes):
        if i < len(snake_body):
            wx, wy, wz = grid_to_world(snake_body[i][0], snake_body[i][1])
            m.position = (wx, wy, wz)
            m.color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            m.scale = (0.9, 0.9, 0.9) if i == 0 else (0.85, 0.85, 0.85)

    while len(snake_meshes) < len(snake_body):
        idx = len(snake_meshes)
        e = create_snake_segment(snake_body[idx][0], snake_body[idx][1], is_head=(idx == 0))
        snake_meshes.append(e)

def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= get_current_speed():
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time() * 3))

create_board()

cam = EditorCamera(
    position=(0, 22, 18),
    rotation=(50, 0, 0),
    rotation_speed=0,
    zoom_speed=0,
    move_speed=0
)
cam.disable()

DirectionalLight(position=(5, 20, -5), rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgb(60, 60, 80))

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

game_over_text = Text(
    text='GAME OVER',
    position=(0, 0.05),
    origin=(0, 0),
    scale=4,
    color=color.red,
    font='Consolas',
    enabled=False
)

restart_text = Text(
    text='Press R to restart',
    position=(0, -0.1),
    origin=(0, 0),
    scale=2,
    color=color.yellow,
    font='Consolas',
    enabled=False
)

init_game()

app.run()
