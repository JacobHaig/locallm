from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

snake_segments = []
snake_direction = Direction.right
next_direction = Direction.right
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None
ground = None
wall_entities = []
snake_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader

def create_board():
    global ground, wall_entities
    ground = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.from_hex('#2d5a27'),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    for x in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
        for z in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
            if x == -GRID_SIZE // 2 or x == GRID_SIZE // 2 or z == -GRID_SIZE // 2 or z == GRID_SIZE // 2:
                wall = Entity(
                    model='cube',
                    scale=(CELL_SIZE, 0.5, CELL_SIZE),
                    position=(x * CELL_SIZE, 0.25, z * CELL_SIZE),
                    color=color.from_hex('#8B4513'),
                    shader=lit_with_shadows_shader
                )
                wall_entities.append(wall)
    for x in range(-GRID_SIZE // 2 + 1, GRID_SIZE // 2):
        for z in range(-GRID_SIZE // 2 + 1, GRID_SIZE // 2):
            if (x + z) % 2 == 0:
                Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                    position=(x * CELL_SIZE, 0.01, z * CELL_SIZE),
                    color=color.from_hex('#3a7a32'),
                    shader=lit_with_shadows_shader
                )

def grid_to_world(gx, gz):
    return (gx * CELL_SIZE, 0.5, gz * CELL_SIZE)

def is_valid_position(pos):
    x, z = pos
    half = GRID_SIZE // 2 - 1
    if x < -half or x > half or z < -half or z > half:
        return False
    for seg in snake_segments:
        if seg.grid_pos == pos:
            return False
    return True

def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
    half = GRID_SIZE // 2 - 1
    while True:
        pos = (random.randint(-half, half), random.randint(-half, half))
        if is_valid_position(pos):
            food_position = pos
            break
    wx, wy, wz = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, wy, wz),
        color=color.from_hex('#ff4444'),
        shader=lit_with_shadows_shader
    )

def create_snake():
    global snake_segments
    start_x, start_z = 0, 0
    head_world = grid_to_world(start_x, start_z)
    head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=head_world,
        color=color.from_hex('#00cc44'),
        shader=lit_with_shadows_shader
    )
    head.grid_pos = (start_x, start_z)
    snake_segments = [head]
    for i in range(1, 3):
        seg_world = grid_to_world(start_x - i, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=seg_world,
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        seg.grid_pos = (start_x - i, start_z)
        snake_segments.append(seg)

def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )

def update_game_over_text():
    global game_over_text, restart_text
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.1),
        anchor='center',
        scale=4,
        color=color.red
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        anchor='center',
        scale=2,
        color=color.white
    )

def restart_game():
    global snake_direction, next_direction, score, game_over, current_speed, move_timer
    global game_over_text, restart_text
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_direction = Direction.right
    next_direction = Direction.right
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)
    create_snake()
    spawn_food()
    update_score_text()

def input(key):
    global snake_direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return
    if key in ('up arrow', 'w'):
        if snake_direction != Direction.down:
            next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if snake_direction != Direction.up:
            next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction.right:
            next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction.left:
            next_direction = Direction.right

def move_snake():
    global snake_direction, next_direction, score, game_over, current_speed

    snake_direction = next_direction
    head = snake_segments[0]
    hx, hz = head.grid_pos
    new_pos = (hx + int(snake_direction.x), hz + int(snake_direction.z))

    half = GRID_SIZE // 2 - 1
    nx, nz = new_pos
    if nx < -half or nx > half or nz < -half or nz > half:
        game_over = True
        update_game_over_text()
        return

    for seg in snake_segments:
        if seg.grid_pos == new_pos:
            game_over = True
            update_game_over_text()
            return

    ate_food = (new_pos == food_position)

    new_head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=grid_to_world(*new_pos),
        color=color.from_hex('#00ff55'),
        shader=lit_with_shadows_shader
    )
    new_head.grid_pos = new_pos

    old_head = snake_segments[0]
    old_head.color = color.from_hex('#009933')
    old_head.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)

    snake_segments.insert(0, new_head)

    if ate_food:
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
        update_score_text()
    else:
        tail = snake_segments.pop()
        destroy(tail)

def update():
    global move_timer, game_over
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()
    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time() * 3))

create_board()
create_snake()
spawn_food()
update_score_text()

app.run()
