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
DirectionalLight(y=20, shadows=True)
EditorCamera()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

for x in range(GRID_SIZE):
    pos = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.3), position=(pos, wall_height / 2, half), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.3), position=(pos, wall_height / 2, -half), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_height, CELL_SIZE), position=(half, wall_height / 2, pos), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_height, CELL_SIZE), position=(-half, wall_height / 2, pos), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gold, origin=(-0.5, 0.5))

game_over_text = Text(
    text='GAME OVER\n\nScore: 0\n\nPress R to restart',
    position=(0, 0),
    scale=3,
    color=color.red,
    origin=(0, 0),
    alignment='center',
    enabled=False,
    background=True
)

snake_body = []
snake_head = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
level = 1


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def spawn_food():
    global food_entity
    free = []
    occupied = set(snake_cells)
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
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
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, snake_head, food_entity, snake_cells
    global direction, next_direction, score, game_over
    global move_timer, current_speed, level

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_cells = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    level = 1

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(gx, start_y),
            color=color.rgb(0, 180, 0) if i > 0 else color.rgb(0, 220, 0),
            shader=lit_with_shadows_shader
        )
        snake_body.append(seg)
        snake_cells.append((gx, start_y))

    snake_head = snake_body[0]
    snake_head.color = color.rgb(0, 255, 0)

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\n\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def update():
    global direction, next_direction, score, game_over
    global move_timer, current_speed, level

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_y = snake_cells[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_cells:
        end_game()
        return

    old_tail = snake_body[-1]
    tail_pos = snake_cells[-1]

    ate = False
    if food_entity and (new_x, new_y) == food_entity.food_pos:
        ate = True

    new_head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=grid_to_world(new_x, new_y),
        color=color.rgb(0, 255, 0),
        shader=lit_with_shadows_shader
    )

    snake_head.color = color.rgb(0, 180, 0)
    snake_head = new_head
    snake_body.insert(0, snake_head)
    snake_cells.insert(0, (new_x, new_y))

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        level = score // 50 + 1
        speed_text.text = f'Speed: {level}'
        current_speed = max(MIN_SPEED, BASE_SPEED - (level - 1) * SPEED_INCREMENT)
        spawn_food()
    else:
        destroy(old_tail)
        snake_body.pop()
        snake_cells.pop(tail_pos and snake_cells[-1] or snake_cells[-1])
        # Fix: properly remove last cell
        # Actually let me redo this logic


# The above has a bug in tail removal. Let me rewrite cleanly.

def update():
    global direction, next_direction, score, game_over
    global move_timer, current_speed, level

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_y = snake_cells[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_cells:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_y) == food_entity.food_pos:
        ate = True

    new_head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=grid_to_world(new_x, new_y),
        color=color.rgb(0, 255, 0),
        shader=lit_with_shadows_shader
    )

    snake_head.color = color.rgb(0, 180, 0)
    snake_head = new_head
    snake_body.insert(0, snake_head)
    snake_cells.insert(0, (new_x, new_y))

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        level = score // 50 + 1
        speed_text.text = f'Speed: {level}'
        current_speed = max(MIN_SPEED, BASE_SPEED - (level - 1) * SPEED_INCREMENT)
        spawn_food()
    else:
        destroy(snake_body[-1])
        snake_body.pop()
        snake_cells.pop()


init_game()
app.run()
