from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 100, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=floor, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(parent=floor, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))

wall_color = color.rgb(80, 80, 80)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='Consolas')
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False, font='Consolas')

snake_body = []
snake_head = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0
pending_directions = []


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    free = []
    occupied = set(snake_cells)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        return
    pos = random.choice(free)
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35 + 0.05, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, snake_cells, direction, next_direction, score
    global game_over, current_speed, move_timer, pending_directions
    global snake_head, food_entity

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_cells = []
    direction = (1, 0)
    next_direction = (1, 0)
    pending_directions = []
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        wx, wz = grid_to_world(gx, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425 + 0.05, wz),
            color=color.rgb(0, 180, 0),
            shader=lit_with_shadows_shader
        )
        snake_body.append(seg)
        snake_cells.append((gx, start_z))

    snake_head = snake_body[0]
    snake_head.color = color.rgb(0, 220, 0)

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def set_direction(new_dir):
    pending_directions.append(new_dir)


def input(key):
    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        set_direction((0, 1))
    elif key in ('down arrow', 's'):
        set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        set_direction((1, 0))


def update(input):
    global direction, next_direction, score, game_over, current_speed
    global move_timer, pending_directions

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    if pending_directions:
        candidate = pending_directions.pop(0)
        if not (candidate[0] == -direction[0] and candidate[1] == -direction[1]):
            direction = candidate
    elif len(pending_directions) == 0:
        pass

    next_direction = direction

    head_gx, head_gz = snake_cells[0]
    new_gx = head_gx + direction[0]
    new_gz = head_gz + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    if (new_gx, new_gz) in snake_cells:
        end_game()
        return

    ate = False
    if food_entity and (new_gx, new_gz) == food_entity.food_pos:
        ate = True

    wx, wz = grid_to_world(new_gx, new_gz)

    if not ate:
        tail = snake_body[-1]
        tail_gx, tail_gz = snake_cells[-1]
        snake_cells.pop()
        snake_body.pop()
        destroy(tail)

    new_head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(wx, CELL_SIZE * 0.425 + 0.05, wz),
        color=color.rgb(0, 220, 0),
        shader=lit_with_shadows_shader
    )
    snake_body.insert(0, new_head)
    snake_cells.insert(0, (new_gx, new_gz))
    snake_head = new_head

    if len(snake_body) > 1:
        snake_body[1].color = color.rgb(0, 180, 0)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


init_game()
app.run()
