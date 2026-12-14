from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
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
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#3a7a32'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.from_hex('#3a7a32'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_height, 0.3),
           position=(0, wall_height / 2, pos + half), color=wall_color,
           shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_height, 0.3),
           position=(0, wall_height / 2, pos - half), color=wall_color,
           shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.2),
           position=(pos + half, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.2),
           position=(pos - half, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=2,
                      color=color.red, origin='center', enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
grow_pending = 0

snake_material = lit_with_shadows_shader
head_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.from_hex('#00cc44'),
            shader=snake_material
        )
        eye_l = Entity(parent=ent, model='sphere', scale=(0.15, 0.15, 0.15),
                       position=(0.2, 0.25, 0.25), color=color.white)
        eye_r = Entity(parent=ent, model='sphere', scale=(0.15, 0.15, 0.15),
                       position=(-0.2, 0.25, 0.25), color=color.white)
        pupil_l = Entity(parent=eye_l, model='sphere', scale=(0.08, 0.08, 0.08),
                         position=(0.05, 0, 0.05), color=color.black)
        pupil_r = Entity(parent=eye_r, model='sphere', scale=(0.08, 0.08, 0.08),
                         position=(-0.05, 0, 0.05), color=color.black)
    else:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.from_hex('#00aa33'),
            shader=snake_material
        )
    return ent


def create_food(gx, gz):
    wx, wz = grid_to_world(gx, gz)
    ent = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    return ent


def spawn_food():
    global food_entity
    occupied = set(snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        cell = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = create_food(cell[0], cell[1])


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, move_timer, current_speed, grow_pending
    global food_entity

    for ent in snake_entities:
        destroy(ent)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    grow_pending = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        ent = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_entities.append(ent)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_snake_visuals():
    for i, ent in enumerate(snake_entities):
        if i < len(snake_segments):
            gx, gz = snake_segments[i]
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                ent.position = (wx, CELL_SIZE * 0.35, wz)
                ent.color = color.from_hex('#00cc44')
            else:
                ent.position = (wx, CELL_SIZE * 0.3, wz)
                brightness = max(0.3, 1.0 - i * 0.03)
                g = int(170 * brightness)
                ent.color = color.rgb(0, g, int(51 * brightness))


def food_animation():
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.5 + abs(sin(time.time * 3)) * 0.2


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


def update():
    global direction, next_direction, score, move_timer, current_speed, grow_pending

    if game_over:
        return

    food_animation()

    move_timer += time.dt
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

    new_head = (new_x, new_z)

    body_to_check = snake_segments[:-1] if grow_pending <= 0 else snake_segments
    if new_head in body_to_check:
        end_game()
        return

    snake_segments.insert(0, new_head)

    if new_head == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                    int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 10
        grow_pending += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()

    if grow_pending > 0:
        grow_pending -= 1
    else:
        removed = snake_segments.pop()
        if snake_entities:
            destroy(snake_entities.pop())

    new_ent = create_snake_segment(new_x, new_z, is_head=True)
    if len(snake_entities) > 0:
        old_head = snake_entities[0]
        old_head.color = color.from_hex('#00aa33')
        for child in list(old_head.children):
            destroy(child)
    snake_entities.insert(0, new_ent)

    update_snake_visuals()


init_game()
app.run()
