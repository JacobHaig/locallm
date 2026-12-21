from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(60, 40, 0.6),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.color(0, 0, 0.7), unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=color.color(0, 0, 0.7), unlit=True)

wall_color = color.rgb(80, 80, 100)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='VeraMono.ttf')
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.orange, origin=(0, 0), enabled=False, font='VeraMono.ttf')

snake_segments = []
snake_entities = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def create_snake_entity(gx, gz, is_head=False):
    c = color.green if not is_head else color.color(120, 80, 0.9)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.35


def init_game():
    global snake_segments, snake_entities, snake_body, direction, next_direction
    global score, game_over, move_timer, current_speed, food_entity, paused

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_entities = []
    snake_body = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    paused = False

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        e = create_snake_entity(gx, start_z, is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer, current_speed, paused

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['escape']:
        application.quit()

    if not held_keys['arrow up'] and not held_keys['arrow down'] and \
       not held_keys['arrow left'] and not held_keys['arrow right'] and \
       not held_keys['w'] and not held_keys['a'] and not held_keys['s'] and not held_keys['d']:
        pass

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    ate = False
    if food_entity:
        fx = int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        fz = int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        if (new_x, new_z) == (fx, fz):
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        snake_body.pop()

    for i, e in enumerate(snake_entities):
        gx, gz = snake_body[i]
        e.x, e.y, e.z = grid_to_world(gx, gz)
        if i == 0:
            e.color = color.color(120, 80, 0.9)
        else:
            brightness = 0.5 + 0.3 * (1 - i / len(snake_body))
            e.color = color.color(120, 70, brightness)

    while len(snake_entities) < len(snake_body):
        gx, gz = snake_body[-1]
        e = create_snake_entity(gx, gz)
        snake_entities.append(e)


def input(key):
    global direction, next_direction

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (-1, 0)


def update_direction():
    global direction
    direction = next_direction


invoke(update_direction, 0)

original_update = update


def wrapped_update():
    global direction
    direction = next_direction
    original_update()


update = wrapped_update

init_game()
app.run()
