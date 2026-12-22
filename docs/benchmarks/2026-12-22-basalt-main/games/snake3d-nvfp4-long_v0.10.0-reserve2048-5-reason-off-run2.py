from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Entity.default_shader = lit_with_shadows_shader

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionLight()
EditorCamera()

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#1a3a1a'),
        parent=board
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#1a3a1a'),
        parent=board
    )

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            Entity(
                model='cube',
                scale=(CELL_SIZE * 0.95, 0.05, CELL_SIZE * 0.95),
                position=(wx, 0.03, wz),
                color=color.from_hex('#3a6b34'),
                parent=board
            )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color, parent=board)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color, parent=board)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color, parent=board)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color, parent=board)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white, font='Consolas')
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.0, color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=1.5, color=color.orange, font='Consolas', enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_body_entities = []
food_entity = None


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.from_hex('#00cc44'),
            texture='white_cube'
        )
        eye_l = Entity(model='sphere', scale=0.15, position=(-0.2, 0.15, 0.35),
                       color=color.white, parent=e)
        Entity(model='sphere', scale=0.08, position=(-0.2, 0.15, 0.42),
               color=color.black, parent=eye_l)
        eye_r = Entity(model='sphere', scale=0.15, position=(0.2, 0.15, 0.35),
                       color=color.white, parent=e)
        Entity(model='sphere', scale=0.08, position=(0.2, 0.15, 0.42),
               color=color.black, parent=eye_r)
    else:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.from_hex('#00aa33'),
            texture='white_cube'
        )
    snake_body_entities.append(e)
    return e


def spawn_food():
    global food, food_entity
    occupied = set(snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food = random.choice(free)
    wx, wz = grid_to_world(food[0], food[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.red,
        texture='white_cube'
    )
    food_entity.y = CELL_SIZE * 0.5


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, food, food_entity, snake_body_entities

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    for i, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    if food_entity:
        food_entity.color = color.gray


def update_snake_visuals():
    for i, (gx, gz) in enumerate(snake_segments):
        if i < len(snake_body_entities):
            wx, wz = grid_to_world(gx, gz)
            e = snake_body_entities[i]
            e.animate_position((wx, e.y, wz), duration=0.05)
            if i == 0:
                dx, dz = direction
                angle = 0
                if dx == 1:
                    angle = 90
                elif dx == -1:
                    angle = -90
                elif dz == 1:
                    angle = 180
                e.animate_rotation_y(angle, duration=0.05)


def step():
    global snake_segments, direction, next_direction, score, game_over
    global current_speed, food

    direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = direction
    new_head = (head_x + dx, head_z + dz)

    nx, nz = new_head
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    if new_head == food:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {current_speed / BASE_SPEED:.1f}x'
        new_seg = create_snake_segment(*snake_segments[-1], is_head=False)
        spawn_food()
    else:
        snake_segments.pop()
        if snake_body_entities:
            removed = snake_body_entities.pop()
            destroy(removed)

    create_snake_segment_at_front()
    update_snake_visuals()


def create_snake_segment_at_front():
    global snake_body_entities
    head_gx, head_gz = snake_segments[0]
    wx, wz = grid_to_world(head_gx, head_gz)

    if snake_body_entities:
        old_head = snake_body_entities[0]
        destroy(old_head)
        snake_body_entities.clear()

    for i, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(i == 0))


def update(input):
    global direction, next_direction, move_timer, game_over

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        step()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * sin(time.time() * 3)


init_game()
app.run()
