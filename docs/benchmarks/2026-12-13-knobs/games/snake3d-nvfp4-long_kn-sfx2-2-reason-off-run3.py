from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

camera.position = (10, 22, 28)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 70, 40)

walls = []
for i in range(GRID_SIZE + 1):
    pos_x = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
           position=(pos_x, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, pos_x), color=wall_color, shader=lit_with_shadows_shader)

grid_lines = Entity(parent=camera.ui)
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5, color=color.red, font='Consolas')
instructions_text = Text(text='Arrow Keys / WASD to move | R to restart', position=(0, -0.45), origin=(0, 0),
                         scale=1.0, color=color.gray, font='Consolas')

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
move_interval = 1.0 / current_speed


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def create_snake():
    global snake_segments, snake_body, direction, next_direction, score, game_over, current_speed, move_interval, move_timer
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed
    move_timer = 0.0
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_y)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=pos,
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
        snake_body.append((gx, start_y))

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    fx, fy = random.choice(free_cells)
    pos = grid_to_world(fx, fy)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(pos[0], 0.5, pos[2]),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    for seg in snake_segments:
        seg.color = color.rgb(150, 50, 50)


def update_speed():
    global current_speed, move_interval
    current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
    move_interval = 1.0 / current_speed
    speed_text.text = f'Speed: {current_speed:.1f}'


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        create_snake()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(dt):
    global direction, next_direction, move_timer, score, game_over

    if game_over:
        return

    move_timer += dt
    if move_timer < move_interval:
        return

    move_timer -= move_interval
    if move_timer < 0:
        move_timer = 0

    direction = next_direction

    head_x, head_y = snake_body[-1]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_y))
    pos = grid_to_world(new_x, new_y)

    head_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=pos,
        color=color.rgb(0, 255, 80),
        shader=lit_with_shadows_shader
    )
    snake_segments.append(head_seg)

    if food_entity and new_x == int((food_entity.position.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5) and \
       new_y == int((food_entity.position.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5):
        score += 1
        score_text.text = f'Score: {score}'
        update_speed()
        spawn_food()
    else:
        old_seg = snake_segments.pop(0)
        destroy(old_seg)
        snake_body.pop(0)

    for i, seg in enumerate(snake_segments):
        ratio = i / max(len(snake_segments) - 1, 1)
        g = int(150 + 105 * ratio)
        seg.color = color.rgb(0, g, int(30 + 50 * ratio))


create_snake()
app.run()
