from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        parent=board,
        position=(pos, 0.06, 0),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        model='cube',
        parent=board,
        position=(0, 0.06, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.0, color=color.gray)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=2.5, color=color.red, visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=1.5, color=color.orange, visible=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gy, is_head=False):
    wx, wz = grid_to_world(gx, gy)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(0, 200, 50) if is_head else color.rgb(0, 160, 40),
        collider='box'
    )
    return seg


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    fx, fy = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fy)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.rgb(220, 30, 30),
        rotation=(0, 45, 0)
    )
    food_entity.food_pos = (fx, fy)


def init_game():
    global snake_segments, snake_body, direction, next_direction
    global score, game_over, move_timer, current_speed, food_entity
    global game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_body = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_y))
        seg = create_snake_segment(gx, start_y, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.visible = False
    restart_text.visible = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.visible = True
    restart_text.visible = True
    for seg in snake_segments:
        seg.color = color.rgb(150, 50, 50)


def move_snake():
    global direction, next_direction, score, current_speed, food_entity

    direction = next_direction
    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    nx, ny = new_head
    if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, new_head)

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        ate = True
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}s'

    if not ate:
        snake_body.pop()

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    for i, (gx, gy) in enumerate(snake_body):
        is_head = (i == 0)
        seg = create_snake_segment(gx, gy, is_head=is_head)
        snake_segments.append(seg)

    if ate:
        spawn_food()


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
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
