from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05, color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

for i in range(GRID_SIZE + 1):
    pos = -HALF + i
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE), position=(pos, 0.01, 0), color=color.from_hex('#3a7a32'))
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02), position=(0, 0.01, pos), color=color.from_hex('#3a7a32'))

for x, z in [(-HALF, -HALF), (-HALF, HALF), (HALF, -HALF), (HALF, HALF)]:
    Entity(model='cube', scale=(0.3, 0.5, 0.3), position=(x, 0.25, z), color=color.from_hex('#8B4513'),
           shader=lit_with_shadows_shader)

for i in range(GRID_SIZE):
    pos = -HALF + i
    if i % 5 == 0:
        Entity(model='cube', scale=(0.15, 0.4, 0.15), position=(pos, 0.2, -HALF - 0.3), color=color.from_hex('#654321'))
        Entity(model='cube', scale=(0.15, 0.4, 0.15), position=(pos, 0.2, HALF + 0.3), color=color.from_hex('#654321'))
        Entity(model='cube', scale=(0.15, 0.4, 0.15), position=(-HALF - 0.3, 0.2, pos), color=color.from_hex('#654321'))
        Entity(model='cube', scale=(0.15, 0.4, 0.15), position=(HALF + 0.3, 0.2, pos), color=color.from_hex('#654321'))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=2.5, color=color.red, origin=(0, 0), background=True)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5, color=color.yellow, origin=(0, 0), visible=False)

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
base_speed = 0.2
current_speed = base_speed
speed_level = 1
occupied = set()


def grid_to_world(gx, gz):
    return (gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        e = Entity(
            model='cube', scale=(0.9, 0.9, 0.9),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye1 = Entity(parent=e, model='sphere', scale=0.2, position=(0.25, 0.2, 0.35), color=color.white)
        Entity(parent=eye1, model='sphere', scale=0.5, position=(0.05, 0, 0), color=color.black)
        eye2 = Entity(parent=e, model='sphere', scale=0.2, position=(-0.25, 0.2, 0.35), color=color.white)
        Entity(parent=eye2, model='sphere', scale=0.5, position=(0.05, 0, 0), color=color.black)
    else:
        e = Entity(
            model='cube', scale=(0.85, 0.85, 0.85),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return e


def spawn_food():
    global food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def init_game():
    global snake_segments, snake_entities, direction, next_direction, score
    global game_over, move_timer, current_speed, speed_level, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = base_speed
    speed_level = 1
    occupied = set(snake_segments)

    snake_entities = []
    for i, (gx, gz) in enumerate(snake_segments):
        snake_entities.append(create_snake_segment(gx, gz, is_head=(i == 0)))

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.text = ''
    restart_text.visible = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.visible = True


def update_direction(new_dir):
    global next_direction
    opposite = (-direction[0], -direction[1])
    if new_dir != opposite:
        next_direction = new_dir


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        update_direction((0, 1))
    elif key in ('down arrow', 's'):
        update_direction((0, -1))
    elif key in ('left arrow', 'a'):
        update_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        update_direction((1, 0))


def update(dt):
    global move_timer, score, game_over, current_speed, speed_level, direction, next_direction

    if game_over:
        if food_entity:
            food_entity.rotation_y += time.dt * 90
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    ate = False
    if food_entity:
        fx = int(food_entity.x + HALF - 0.5)
        fz = int(food_entity.z + HALF - 0.5)
        if (new_x, new_z) == (fx, fz):
            ate = True

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        speed_level = score // 50 + 1
        current_speed = max(0.06, base_speed - (speed_level - 1) * 0.015)
        speed_text.text = f'Speed: {speed_level}'
        spawn_food()
    else:
        removed = snake_segments.pop()
        occupied.discard(removed)

    for i, e in enumerate(snake_entities):
        gx, gz = snake_segments[i]
        e.animate_position(grid_to_world(gx, gz), duration=0.05)

    while len(snake_entities) < len(snake_segments):
        idx = len(snake_entities)
        snake_entities.append(create_snake_segment(*snake_segments[idx], is_head=False))

    if snake_entities:
        head = snake_entities[0]
        if direction == (1, 0):
            head.rotation_y = 90
        elif direction == (-1, 0):
            head.rotation_y = -90
        elif direction == (0, 1):
            head.rotation_y = 0
        elif direction == (0, -1):
            head.rotation_y = 180

    if food_entity:
        food_entity.rotation_y += time.dt * 180
        food_entity.y = 0.5 + 0.1 * (1 + __import__('math').sin(Time.time * 4))


init_game()
app.run()
