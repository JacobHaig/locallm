from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.008
MIN_SPEED = 0.07

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(30, 60, 30),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.02, 0),
        color=color.color(30, 40, 45)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.02, offset),
        color=color.color(30, 40, 45)
    )

wall_color = color.color(200, 70, 40)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

for pos, sc in [
    ((0, wall_height / 2, half + 0.15), (GRID_SIZE * CELL_SIZE + 0.6, wall_height, 0.3)),
    ((0, wall_height / 2, -half - 0.15), (GRID_SIZE * CELL_SIZE + 0.6, wall_height, 0.3)),
    ((half + 0.15, wall_height / 2, 0), (0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.6)),
    ((-half - 0.15, wall_height / 2, 0), (0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.6)),
]:
    Entity(model='cube', scale=sc, position=pos, color=wall_color,
           shader=lit_with_shadows_shader, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.gray(0.7), font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0, 0), font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.12), scale=1.5,
                    color=color.orange, origin=(0, 0), font='VeraMono.ttf')

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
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
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = CELL_SIZE * 0.5


def init_game():
    global snake_segments, snake_body, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gz = start_z
        wx, wz = grid_to_world(gx, gz)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425, wz),
            color=color.green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
        snake_body.append((gx, gz))
        occupied.add((gx, gz))

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg.color = color.red


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


def update(input):
    global direction, next_direction, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)
    occupied.add(new_head)

    wx, wz = grid_to_world(new_head[0], new_head[1])
    head_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(wx, CELL_SIZE * 0.425, wz),
        color=color.color(120, 80, 55),
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, head_seg)

    if new_head == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                    int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        tail = snake_body.pop()
        occupied.discard(tail)
        tail_seg = snake_segments.pop()
        destroy(tail_seg)

    for i, seg in enumerate(snake_segments):
        ratio = i / max(len(snake_segments) - 1, 1)
        g = 200 - int(ratio * 100)
        seg.color = color.color(120, 80, max(20, g - 30))

    if food_entity:
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
