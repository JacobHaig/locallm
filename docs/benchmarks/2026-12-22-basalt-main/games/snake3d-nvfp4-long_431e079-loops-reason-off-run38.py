from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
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
    Entity(model='cube', scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_mat)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
           position=(0, 0.01, pos), color=grid_line_mat)

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0.5), origin='center',
                      scale=3, color=color.red, font='VeraMono.ttf')
restart_text = Text(text='', position=(0, 0.38), origin='center',
                    scale=1.5, color=color.orange, font='VeraMono.ttf')

snake_entities = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
move_timer = 0
move_delay = MOVE_DELAY_START
game_over = False
score = 0
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                   position=(wx, CELL_SIZE * 0.35, wz),
                   color=color.from_hex('#00cc44'),
                   shader=lit_with_shadows_shader)
    else:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                   position=(wx, CELL_SIZE * 0.3, wz),
                   color=color.from_hex('#009933'),
                   shader=lit_with_shadows_shader)
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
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
    global snake_body, snake_entities, direction, next_direction
    global move_timer, move_delay, game_over, score, food_entity, paused

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        snake_body.append((start_x, start_z - i))

    for i, seg in enumerate(snake_body):
        e = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_entities.append(e)

    direction = (0, 1)
    next_direction = (0, 1)
    move_timer = 0
    move_delay = MOVE_DELAY_START
    game_over = False
    score = 0
    paused = False

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_snake():
    global direction, next_direction, score, move_delay, food_entity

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
    head_entity = create_snake_segment(new_head[0], new_head[1], is_head=True)
    snake_entities.insert(0, head_entity)

    if len(snake_entities) > 1:
        old_head = snake_entities[1]
        old_head.color = color.from_hex('#009933')
        old_head.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)

    if food_entity and new_head[0] == int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5) and \
       new_head[1] == int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5):
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {move_delay:.3f}s'
        destroy(food_entity)
        food_entity = None
        spawn_food()
    else:
        tail = snake_body.pop()
        if snake_entities:
            destroy(snake_entities.pop())


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_delay:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
