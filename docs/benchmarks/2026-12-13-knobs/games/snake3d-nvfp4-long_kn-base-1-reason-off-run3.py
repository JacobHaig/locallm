```python
from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=floor, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(28, 100, 28))
    Entity(parent=floor, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.rgb(28, 100, 28))

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=1.5,
                    color=color.orange, origin='center', enabled=False)

snake_body = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_started = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    c = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity, snake_started

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        old = snake_body.pop()
        if snake_body:
            destroy(snake_body[-1][2])
            snake_body[-1] = (snake_body[-1][0], snake_body[-1][1])
    else:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    snake_body.insert(0, (new_x, new_z))

    if not ate:
        snake_body.pop()

    if ate:
        spawn_food()

    for e in snake_body:
        destroy(e[2])
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_started = False

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        create_snake_segment(gx, start_z, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, current_speed, snake_started

    if not snake_started:
        return

    snake_direction = next