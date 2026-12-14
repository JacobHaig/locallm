from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_STEP = 0.004

board_center = (GRID * CELL) / 2 - CELL / 2

floor = Entity(
    model='cube',
    scale=(GRID * CELL + 1, 0.1, GRID * CELL + 1),
    position=(board_center, -0.05, board_center),
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID + 1, GRID + 1),
)

grid_lines = Entity(parent=floor)
for i in range(GRID + 1):
    Entity(
        parent=floor,
        model='cube',
        scale=(0.02, 0.12, GRID * CELL + 1),
        position=(i * CELL - 0.5, 0.01, board_center),
        color=color.from_hex('#3a7a33'),
    )
    Entity(
        parent=floor,
        model='cube',
        scale=(GRID * CELL + 1, 0.12, 0.02),
        position=(board_center, 0.01, i * CELL - 0.5),
        color=color.from_hex('#3a7a33'),
    )

for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(
                model='cube',
                scale=(CELL - 0.04, 0.02, CELL - 0.04),
                position=(x * CELL, 0.01, z * CELL),
                color=color.from_hex('#346b2e'),
            )

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3

Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
       position=(board_center, wall_h / 2, -wall_t / 2), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
       position=(board_center, wall_h / 2, GRID * CELL - 0.5 + wall_t / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL + wall_t * 2),
       position=(-wall_t / 2, wall_h / 2, board_center), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL + wall_t * 2),
       position=(GRID * CELL - 0.5 + wall_t / 2, wall_h / 2, board_center), color=wall_color)

camera.position = (board_center, 22, board_center - 14)
camera.rotation = (52, 0, 0)
camera.fov = 50

Direction = Vec3

DIR_UP = Vec3(0, 0, 1)
DIR_DOWN = Vec3(0, 0, -1)
DIR_LEFT = Vec3(-1, 0, 0)
DIR_RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    (0, 0, 1): (0, 0, -1),
    (0, 0, -1): (0, 0, 1),
    (-1, 0, 0): (1, 0, 0),
    (1, 0, 0): (-1, 0, 0),
}

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.8, color=color.white,
                  font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.2, color=color.gray,
                  font='Consolas')

game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), origin='center',
                    scale=1.5, color=color.orange, font='Consolas', enabled=False)

snake_segments = []
snake_direction = DIR_RIGHT
next_direction = DIR_RIGHT
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0.0
current_speed = SPEED_START
snake_body = []


def cell_to_world(pos):
    return Vec3(pos[0] * CELL, 0.4, pos[1] * CELL)


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=cell_to_world(food_pos),
        color=color.red,
        texture='white_cube',
    )
    food_entity.y = 0.45


def create_snake():
    global snake_body, snake_segments, snake_direction, next_direction
    snake_body = []
    snake_segments = []
    start_x = GRID // 2
    start_z = GRID // 2
    for i in range(3):
        pos = (start_x - i, start_z)
        snake_body.append(pos)
        seg = Entity(
            model='cube',
            scale=(0.85, 0.8, 0.85),
            position=cell_to_world(pos),
            color=color.from_hex('#00cc44') if i == 0 else color.from_hex('#009933'),
            texture='white_cube',
        )
        if i == 0:
            seg.scale = (0.9, 0.9, 0.9)
            seg.color = color.from_hex('#33ff66')
        snake_segments.append(seg)
    snake_direction = DIR_RIGHT
    next_direction = DIR_RIGHT


def add_segment():
    global snake_segments
    last = snake_body[-1]
    snake_body.append(last)
    seg = Entity(
        model='cube',
        scale=(0.85, 0.8, 0.85),
        position=cell_to_world(last),
        color=color.from_hex('#009933'),
        texture='white_cube',
    )
    snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#660000')
    if food_entity:
        food_entity.color = color.gray


def restart():
    global score, game_over, current_speed, move_timer
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0
    game_over_text.enabled = False
    restart_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None
    create_snake()
    spawn_food()


def input(key):
    global next_direction, snake_direction
    if game_over:
        if key == 'r':
            restart()
        return

    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = DIR_UP
    elif key in ('down arrow', 's'):
        new_dir = DIR_DOWN
    elif key in ('left arrow', 'a'):
        new_dir = DIR_LEFT
    elif key in ('right arrow', 'd'):
        new_dir = DIR_RIGHT

    if new_dir:
        opp = OPPOSITE.get(tuple(snake_direction))
        if opp is None or tuple(new_dir) != opp:
            next_direction = new_dir


def update(input):
    global move_timer, score, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer -= current_speed

    snake_direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + int(snake_direction.x), head[2] + int(snake_direction.z))

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        end_game()
        return

    if new_head in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, new_head)

    ate = (new_head == food_pos)

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_STEP)
        speed_text.text = f'Speed: {current_speed:.3f}'
        spawn_food()
    else:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        seg.position = cell_to_world(snake_body[i])
        if i == 0:
            seg.color = color.from_hex('#33ff66')
        elif i % 2 == 0:
            seg.color = color.from_hex('#009933')
        else:
            seg.color = color.from_hex('#007722')

    if food_entity:
        food_entity.y = 0.45 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


create_snake()
spawn_food()

app.run()
