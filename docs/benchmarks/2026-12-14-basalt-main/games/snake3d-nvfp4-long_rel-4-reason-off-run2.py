from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a32')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.5), origin='center',
                      scale=3, color=color.red, enabled=False,
                      font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.yellow, font='Consolas')

snake_segments = []
snake_entities = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
occupied = set()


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
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.from_hex('#ff3333'),
                         shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    snake_segments = []
    snake_entities = []
    occupied = set()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z - i
        snake_segments.append((start_x, gz))
        occupied.add((start_x, gz))
        e = create_snake_segment(start_x, gz, is_head=(i == 0))
        snake_entities.append(e)

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    speed_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer
    global current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head_x, head_z = snake_segments[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)
    head_entity = create_snake_segment(new_x, new_z, is_head=True)
    snake_entities.insert(0, head_entity)

    if (new_x, new_z) == (snake_segments[1][0], snake_segments[1][1]) if len(snake_segments) > 1 else False:
        pass

    ate = False
    if food_entity:
        fx, fz = grid_to_world(*[c for c in snake_segments[0]])
        food_gx = int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        food_gz = int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        if (new_x, new_z) == (food_gx, food_gz):
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}s'
        spawn_food()
    else:
        removed = snake_segments.pop()
        occupied.discard(removed)
        if snake_entities:
            old_entity = snake_entities.pop()
            destroy(old_entity)

    for i, e in enumerate(snake_entities):
        gx, gz = snake_segments[i]
        wx, wz = grid_to_world(gx, gz)
        if i == 0:
            e.position = (wx, CELL_SIZE * 0.35, wz)
            e.color = color.from_hex('#00cc44')
        else:
            e.position = (wx, CELL_SIZE * 0.3, wz)
            shade = max(0, 1 - i * 0.02)
            e.color = color.from_hex('#009933') * shade if shade > 0 else color.from_hex('#006622')

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * sin(time.time * 3)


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


init_game()
app.run()
