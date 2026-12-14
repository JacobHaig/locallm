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
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_mat = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_mat)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_mat)

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=3, color=color.red, font='VeraMono.ttf')
speed_text = Text(text='', position=(0.85, 0.45), origin=(1, 0.5),
                  scale=1.5, color=color.yellow, font='VeraMono.ttf')

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_grow = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                     position=(wx, CELL_SIZE * 0.35, wz),
                     color=color.from_hex('#00cc44'),
                     shader=lit_with_shadows_shader)
    else:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                     position=(wx, CELL_SIZE * 0.3, wz),
                     color=color.from_hex('#009933'),
                     shader=lit_with_shadows_shader)
    return seg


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
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.from_hex('#ff3333'),
                         shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_body, direction, next_direction
    global score, game_over, move_timer, current_speed, food_entity, snake_grow
    global game_over_text, score_text, speed_text

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    snake_grow = False

    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def update():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, food_entity, snake_grow

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or \
       new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, new_head)

    wx, wz = grid_to_world(new_head[0], new_head[1])
    new_seg = create_snake_segment(new_head[0], new_head[1], is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        snake_segments[1].color = color.from_hex('#00cc44')

    if len(snake_body) > 1:
        old_tail = snake_body[-1]
        wx2, wz2 = grid_to_world(old_tail[0], old_tail[1])
        snake_segments[-1].position = (wx2, CELL_SIZE * 0.3, wz2)
        snake_segments[-1].scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)
        snake_segments[-1].color = color.from_hex('#009933')

    ate = False
    if food_entity:
        food_pos = (int(round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5)),
                    int(round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5)))
        if new_head == food_pos:
            ate = True

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        if len(snake_body) > 0:
            snake_body.pop()
            if len(snake_segments) > 0:
                destroy(snake_segments.pop())


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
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


init_game()
app.run()
