from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.008
MIN_SPEED = 0.08

snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body = []
food_entity = None
game_over_text = None
score_text = None
wall_objects = []
grid_lines = []

def grid_to_world(gx, gy):
    return Vec3(gx * CELL_SIZE - (GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE) / 2, 0.5, gy * CELL_SIZE - (GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE) / 2)

def world_to_grid(pos):
    offset = (GRID_SIZE * CELL_SIZE - CELL_SIZE) / 2
    gx = round((pos.x + offset) / CELL_SIZE)
    gy = round((pos.z + offset) / CELL_SIZE)
    return gx, gy

def create_board():
    floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
                   position=(0, 0, 0), color=color.rgb(34, 85, 34), texture='white_cube',
                   texture_scale=(GRID_SIZE, GRID_SIZE))
    for i in range(GRID_SIZE + 1):
        offset = (GRID_SIZE * CELL_SIZE - CELL_SIZE) / 2
        x = i * CELL_SIZE - offset - CELL_SIZE / 2
        if i == 0:
            x = i * CELL_SIZE - offset
        line1 = Entity(model='cube', position=(x, 0.01, 0), scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                       color=color.rgb(50, 120, 50))
        line2 = Entity(model='cube', position=(0, 0.01, x), scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                       color=color.rgb(50, 120, 50))

def create_walls():
    offset = (GRID_SIZE * CELL_SIZE - CELL_SIZE) / 2
    wall_color = color.rgb(100, 100, 100)
    wall_h = 1.0
    wall_t = 0.3
    half = GRID_SIZE * CELL_SIZE / 2

    walls = [
        {'pos': (0, wall_h / 2, half + wall_t / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)},
        {'pos': (0, wall_h / 2, -half - wall_t / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)},
        {'pos': (half + wall_t / 2, wall_h / 2, 0), 'scale': (wall_t, wall_h, GRID_SIZE * CELL_SIZE)},
        {'pos': (-half - wall_t / 2, wall_h / 2, 0), 'scale': (wall_t, wall_h, GRID_SIZE * CELL_SIZE)},
    ]
    for w in walls:
        wall = Entity(model='cube', position=w['pos'], scale=w['scale'], color=wall_color,
                      collider='box')
        wall_objects.append(wall)

def create_snake():
    global snake_segments, snake_body, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_segments = []
    snake_body = []
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_y)
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=pos, color=color.rgb(0, 200, 0))
        snake_segments.append(seg)
        snake_body.append((gx, start_y))

    head = snake_segments[0]
    head.color = color.rgb(0, 255, 80)

def spawn_food():
    global food_position, food_entity
    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    pos = grid_to_world(food_position[0], food_position[1])

    if food_entity:
        destroy(food_entity)

    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=pos, color=color.rgb(255, 50, 50))
    food_entity.y = 0.5

def update_score():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45), scale=2,
                      color=color.white, origin=(-0.5, 0.5))

def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=2.5,
                          color=color.red, origin=(0, 0), background=True)

def restart():
    global game_over, score, current_speed, move_timer, game_over_text, food_entity
    game_over = False
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None

    if food_entity:
        destroy(food_entity)
        food_entity = None

    for seg in snake_segments:
        destroy(seg)

    create_snake()
    spawn_food()
    update_score()

def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart()
        return

    if key in ['up arrow', 'w']:
        if snake_direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ['down arrow', 's']:
        if snake_direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ['left arrow', 'a']:
        if snake_direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ['right arrow', 'd']:
        if snake_direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)

def move_snake():
    global snake_direction, next_direction, snake_body, score, current_speed, food_position

    snake_direction = next_direction

    head_gx, head_gy = snake_body[0]
    new_gx = head_gx + int(snake_direction.x)
    new_gy = head_gy + int(snake_direction.z)

    # Check wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if (new_gx, new_gy) in snake_body:
        end_game()
        return

    # Move snake
    new_pos = grid_to_world(new_gx, new_gy)

    # Check food
    ate = False
    if (new_gx, new_gy) == food_position:
        ate = True
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        update_score()

    # Add new head
    new_head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                      position=new_pos, color=color.rgb(0, 255, 80))
    snake_segments.insert(0, new_head)
    snake_body.insert(0, (new_gx, new_gy))

    # Remove old tail if not eating
    if not ate:
        old_seg = snake_segments.pop()
        destroy(old_seg)
        snake_body.pop()
    else:
        spawn_food()

    # Update colors
    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.rgb(0, 255, 80)
        else:
            brightness = max(100, 200 - i * 5)
            seg.color = color.rgb(0, brightness, int(brightness * 0.4))

def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    # Rotate food
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + sin(time.time() * 3) * 0.1

# Setup
Camera.position = (0, 22, -18)
Camera.rotation = (50, 0, 0)
Camera.fov = 60

DirectionalLight(position=(10, 20, -10), shadows=True)
AmbientLight(color=color.rgb(80, 80, 80))

create_board()
create_walls()
create_snake()
spawn_food()
update_score()

app.run()
