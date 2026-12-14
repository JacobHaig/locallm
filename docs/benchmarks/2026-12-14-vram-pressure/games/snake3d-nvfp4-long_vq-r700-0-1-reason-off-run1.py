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
Sky(0.4, 0.5, 0.6)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', position=(pos, 0.06, 0),
           scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE), color=color.from_hex('#3a6b33'))
    Entity(parent=grid_lines, model='cube', position=(0, 0.06, pos),
           scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03), color=color.from_hex('#3a6b33'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', position=(0, wall_height / 2, half), scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_height / 2, -half), scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half, wall_height / 2, 0), scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half, wall_height / 2, 0), scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5), scale=2, color=color.white, font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.5), origin=(0, 0), scale=3, color=color.red, font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5), scale=1.5, color=color.yellow, font='VeraMono.ttf')

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = None
game_over = False
score = 0
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gy, is_head=False):
    wx, wz = grid_to_world(gx, gy)
    if is_head:
        seg = Entity(
            model='cube',
            position=(wx, 0.4, wz),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        Entity(parent=seg, model='cube', position=(0.2, 0.15, 0.35), scale=(0.15, 0.15, 0.1), color=color.white)
        Entity(parent=seg, model='cube', position=(-0.2, 0.15, 0.35), scale=(0.15, 0.15, 0.1), color=color.white)
        Entity(parent=seg, model='cube', position=(0.2, 0.15, 0.4), scale=(0.08, 0.08, 0.05), color=color.black)
        Entity(parent=seg, model='cube', position=(-0.2, 0.15, 0.4), scale=(0.08, 0.08, 0.05), color=color.black)
    else:
        seg = Entity(
            model='cube',
            position=(wx, 0.35, wz),
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=(wx, 0.4, wz),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_direction, next_direction, game_over, score, move_interval, current_speed
    global food_entity, food_position, move_timer

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (0, 1)
    next_direction = (0, 1)
    game_over = False
    score = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    move_timer = 0

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx, gy = start_x, start_y - i
        snake_segments.append((gx, gy))

    for i, (gx, gy) in enumerate(snake_segments):
        create_snake_segment(gx, gy, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    speed_text.text = ''


def update():
    global snake_direction, next_direction, game_over, score, move_timer, move_interval, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0

    snake_direction = next_direction

    head_x, head_y = snake_segments[0]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        trigger_game_over()
        return

    if (new_x, new_y) in snake_segments:
        trigger_game_over()
        return

    snake_segments.insert(0, (new_x, new_y))

    ate = False
    if (new_x, new_y) == food_position:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_segments)}'

    if not ate:
        snake_segments.pop()

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    for i, (gx, gy) in enumerate(snake_segments):
        create_snake_segment(gx, gy, is_head=(i == 0))

    if ate:
        spawn_food()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + 0.1 * abs(sin(time.time() * 3))


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
