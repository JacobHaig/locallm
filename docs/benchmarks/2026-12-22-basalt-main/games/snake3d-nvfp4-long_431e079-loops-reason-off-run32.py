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
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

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
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        y=0.0,
        x=pos,
        parent=grid_lines,
        color=color.from_hex('#1a3a1a'),
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        y=0.0,
        z=pos,
        parent=grid_lines,
        color=color.from_hex('#1a3a1a'),
        shader=lit_with_shadows_shader
    )

wall_color = color.from_hex('#8b4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5), y=wall_height / 2, z=half + 0.25, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5), y=wall_height / 2, z=-half - 0.25, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1), y=wall_height / 2, x=half + 0.25, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1), y=wall_height / 2, x=-half - 0.25, color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def create_snake_segment(gx, gz, is_head=False):
    x, z = grid_to_world(gx, gz)
    if is_head:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(x, CELL_SIZE * 0.35, z),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        Entity(model='sphere', scale=0.15, position=(-0.2, 0.15, -0.25), parent=ent, color=color.black)
        Entity(model='sphere', scale=0.15, position=(0.2, 0.15, -0.25), parent=ent, color=color.black)
    else:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=(x, CELL_SIZE * 0.3, z),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return ent


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = CELL_SIZE * 0.5


def init_game():
    global snake_body, snake_entities, direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity, game_over_text

    for ent in snake_entities:
        destroy(ent)
    snake_body = []
    snake_entities = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))

    for i, (gx, gz) in enumerate(snake_body):
        ent = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_entities.append(ent)

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def update():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, food_entity

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)

    ate = False
    if food_entity and abs(wx - food_entity.x) < 0.1 and abs(wz - food_entity.z) < 0.1:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()

    if not ate:
        snake_body.pop()

    for ent in snake_entities:
        destroy(ent)
    snake_entities = []

    for i, (gx, gz) in enumerate(snake_body):
        ent = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_entities.append(ent)

    if food_entity:
        food_entity.y = CELL_SIZE * 0.5 + abs(sin(time.real_time * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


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
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


init_game()
app.run()
