from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
Direction = Vec3

snake_segments = []
snake_direction = Direction.right
next_direction = Direction.right
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = SPEED_START
snake_body_entities = []
snake_head_entity = None
grid_lines = []
floor_entity = None
score_text = None
game_over_text = None
restart_text = None
occupied = set()

def create_board():
    global floor_entity
    floor_entity = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.from_hex('#2d5a27'),
        shader=lit_with_shadows_shader
    )
    half = GRID_SIZE * CELL_SIZE / 2
    wall_color = color.from_hex('#1a1a2e')
    wall_height = 0.5
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half), color=wall_color,
           shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half), color=wall_color,
           shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader)

def grid_to_world(gx, gz):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2
    wx = gx * CELL_SIZE - offset
    wz = gz * CELL_SIZE - offset
    return (wx, 0.5, wz)

def world_to_grid(wx, wz):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2
    gx = round((wx + offset) / CELL_SIZE)
    gz = round((wz + offset) / CELL_SIZE)
    return (gx, gz)

def create_snake():
    global snake_segments, snake_body_entities, snake_head_entity, snake_direction, next_direction
    snake_segments = []
    snake_body_entities = []
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = Direction.right
    next_direction = Direction.right
    for i in range(3):
        gx = start_x - i
        gz = start_z
        snake_segments.append((gx, gz))
        pos = grid_to_world(gx, gz)
        if i == 0:
            snake_head_entity = Entity(
                model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=pos, color=color.from_hex('#00e676'),
                shader=lit_with_shadows_shader
            )
            eye_l = Entity(model='sphere', scale=0.15, position=(0.2, 0.15, -0.25),
                           color=color.black, parent=snake_head_entity)
            eye_r = Entity(model='sphere', scale=0.15, position=(0.2, 0.15, 0.25),
                           color=color.black, parent=snake_head_entity)
        else:
            shade = max(0.3, 1.0 - i * 0.08)
            c = color.from_hex('#00e676')
            body_color = color(c.red * shade, c.green * shade, c.blue * shade)
            seg = Entity(
                model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=pos, color=body_color,
                shader=lit_with_shadows_shader
            )
            snake_body_entities.append(seg)

def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    pos = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(pos[0], 0.6, pos[2]),
        color=color.from_hex('#ff1744'),
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45

def create_ui():
    global score_text, game_over_text, restart_text
    score_text = Text(text=f'Score: 0', position=(-0.85, 0.45),
                      scale=2, color=color.white, font='Consolas')
    game_over_text = Text(text='', position=(0, 0.05), origin=(0, 0),
                          scale=3, color=color.red, font='Consolas')
    restart_text = Text(text='', position=(0, -0.1), origin=(0, 0),
                        scale=1.8, color=color.yellow, font='Consolas')

def update_score():
    global score_text
    score_text.text = f'Score: {score}'

def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    if snake_head_entity:
        snake_head_entity.color = color.from_hex('#ff1744')

def restart_game():
    global score, game_over, current_speed, move_timer, occupied
    global snake_direction, next_direction, food_entity, food_position
    global game_over_text, restart_text, snake_body_entities, snake_head_entity

    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0
    occupied = set()
    game_over_text.text = ''
    restart_text.text = ''

    for seg in snake_body_entities:
        destroy(seg)
    snake_body_entities = []
    if snake_head_entity:
        destroy(snake_head_entity)
        snake_head_entity = None
    if food_entity:
        destroy(food_entity)
        food_entity = None

    create_snake()
    for seg in snake_segments:
        occupied.add(seg)
    spawn_food()
    update_score()

def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if next_direction != Direction.down:
            next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if next_direction != Direction.up:
            next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if next_direction != Direction.right:
            next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if next_direction != Direction.left:
            next_direction = Direction.right

def move_snake():
    global snake_direction, next_direction, score, current_speed, occupied, game_over

    snake_direction = next_direction
    head = snake_segments[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in occupied:
        end_game()
        return

    ate = (new_head == food_position)

    if not ate:
        tail = snake_segments[-1]
        occupied.discard(tail)
        snake_segments.pop()
        if snake_body_entities:
            destroy(snake_body_entities.pop())

    snake_segments.insert(0, new_head)
    occupied.add(new_head)

    if ate:
        score += 1
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        update_score()

        shade = max(0.3, 1.0 - len(snake_segments) * 0.03)
        c = color.from_hex('#00e676')
        body_color = color(c.red * shade, c.green * shade, c.blue * shade)
        pos = grid_to_world(*new_head)
        seg = Entity(
            model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=pos, color=body_color,
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(seg)

        spawn_food()

    offset = (GRID_SIZE - 1) * CELL_SIZE / 2
    for i, (gx, gz) in enumerate(snake_segments):
        wx = gx * CELL_SIZE - offset
        wz = gz * CELL_SIZE - offset
        if i == 0 and snake_head_entity:
            snake_head_entity.position = (wx, 0.5, wz)
            angle = 0
            if snake_direction == Direction.right:
                angle = 0
            elif snake_direction == Direction.left:
                angle = 180
            elif snake_direction == Direction.up:
                angle = 90
            elif snake_direction == Direction.down:
                angle = -90
            snake_head_entity.rotation_y = angle
        elif i > 0 and i - 1 < len(snake_body_entities):
            snake_body_entities[i - 1].position = (wx, 0.5, wz)

def update(input):
    global move_timer, game_over
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.6 + 0.15 * abs(sin(time.time() * 3))

create_board()
create_snake()
for seg in snake_segments:
    occupied.add(seg)
spawn_food()
create_ui()

app.run()
