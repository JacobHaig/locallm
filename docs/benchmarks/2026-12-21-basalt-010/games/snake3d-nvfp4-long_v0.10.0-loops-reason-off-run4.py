from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_body = []
food_entity = None
score_text = None
game_over_text = None
restart_text = None
direction_queue = []

def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wy = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wy)

def create_board():
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, 0, 0),
        color=color.from_hex('#2d5a27'),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            scale=(0.05, 0.12, GRID_SIZE * CELL_SIZE),
            position=(pos, 0.01, 0),
            color=color.from_hex('#3a7a33'),
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.05),
            position=(0, 0.01, pos),
            color=color.from_hex('#3a7a33'),
            shader=lit_with_shadows_shader
        )

def create_walls():
    wall_color = color.from_hex('#8B4513')
    half = GRID_SIZE * CELL_SIZE / 2
    wall_height = 1.0
    wall_thickness = 0.3

    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
        position=(0, wall_height / 2, half + wall_thickness / 2),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
        position=(0, wall_height / 2, -half - wall_thickness / 2),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
        position=(half + wall_thickness / 2, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
        position=(-half - wall_thickness / 2, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )

def create_snake_head(gx, gy):
    pos = grid_to_world(gx, gy)
    head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=pos,
        color=color.from_hex('#00cc44'),
        shader=lit_with_shadows_shader,
        collider='box'
    )
    eye_offset1 = Vec3(0.2, 0.2, 0.3)
    eye_offset2 = Vec3(-0.2, 0.2, 0.3)
    Entity(parent=head, model='sphere', scale=0.2, position=eye_offset1, color=color.white)
    Entity(parent=head, model='sphere', scale=0.2, position=eye_offset2, color=color.white)
    Entity(parent=head, model='sphere', scale=0.1, position=eye_offset1 + Vec3(0, 0.05, 0.05), color=color.black)
    Entity(parent=head, model='sphere', scale=0.1, position=eye_offset2 + Vec3(0, 0.05, 0.05), color=color.black)
    return head

def create_snake_body_segment(gx, gy):
    pos = grid_to_world(gx, gy)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=pos,
        color=color.from_hex('#009933'),
        shader=lit_with_shadows_shader
    )
    return seg

def create_food(gx, gy):
    global food_entity
    if food_entity:
        destroy(food_entity)
    pos = grid_to_world(gx, gy)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=pos,
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5

def spawn_food():
    global food_position
    occupied = set()
    for seg in snake_segments:
        occupied.add((seg[0], seg[1]))
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if free_cells:
        food_position = random.choice(free_cells)
        create_food(food_position[0], food_position[1])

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

def show_game_over():
    global game_over_text, restart_text
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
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

def hide_game_over():
    global game_over_text, restart_text
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

def reset_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, snake_body, food_position
    global direction_queue

    for seg in snake_body:
        destroy(seg)
    snake_body = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = [(10, 10), (9, 10), (8, 10)]
    snake_direction = RIGHT
    next_direction = RIGHT
    direction_queue = []
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    head = create_snake_head(snake_segments[0][0], snake_segments[0][1])
    snake_body.append(head)
    for i in range(1, len(snake_segments)):
        seg = create_snake_body_segment(snake_segments[i][0], snake_segments[i][1])
        snake_body.append(seg)

    spawn_food()
    update_score_text()
    hide_game_over()

def check_collision(gx, gy):
    if gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE:
        return True
    for seg in snake_segments:
        if seg[0] == gx and seg[1] == gy:
            return True
    return False

def game_update():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, direction_queue

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0

    if direction_queue:
        new_dir = direction_queue.pop(0)
        if new_dir != OPPOSITE[snake_direction]:
            snake_direction = new_dir
            next_direction = new_dir

    head_gx, head_gy = snake_segments[0]
    new_gx = head_gx + int(snake_direction.x)
    new_gy = head_gy + int(snake_direction.z)

    if check_collision(new_gx, new_gy):
        game_over = True
        show_game_over()
        return

    snake_segments.insert(0, (new_gx, new_gy))

    ate = False
    if food_position and (new_gx, new_gy) == food_position:
        score += 1
        ate = True
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        update_score_text()
        spawn_food()

    if not ate:
        snake_segments.pop()

    for i, seg in enumerate(snake_body):
        pos = grid_to_world(snake_segments[i][0], snake_segments[i][1])
        seg.position = pos

    if food_entity:
        food_entity.rotation_y += 90 * time.dt * current_speed
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time * 3))

def input(key):
    global direction_queue, snake_direction

    if key == 'r':
        reset_game()
        return

    if game_over:
        return

    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = UP
    elif key in ('down arrow', 's'):
        new_dir = DOWN
    elif key in ('left arrow', 'a'):
        new_dir = LEFT
    elif key in ('right arrow', 'd'):
        new_dir = RIGHT

    if new_dir:
        last_dir = direction_queue[-1] if direction_queue else snake_direction
        if new_dir != OPPOSITE[last_dir] and new_dir != last_dir:
            direction_queue.append(new_dir)

def update():
    game_update()

def camera_look():
    app.camera.position = (0, 22, -18)
    app.camera.rotation = (50, 0, 0)

create_board()
create_walls()
reset_game()
camera_look()

DirectionalLight(position=(5, 20, -5), shadows=True)
AmbientLight(color=color(0.4, 0.4, 0.4))

app.run()
