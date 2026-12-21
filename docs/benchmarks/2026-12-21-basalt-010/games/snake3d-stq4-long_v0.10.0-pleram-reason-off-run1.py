from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
WALL_HEIGHT = 0.5

# Colors
SNAKE_HEAD_COLOR = color.green
SNAKE_BODY_COLOR = color.lime
FOOD_COLOR = color.red
FLOOR_COLOR = color.dark_gray
WALL_COLOR = color.gray
GRID_LINE_COLOR = color.rgb(60, 60, 60)

# Game state
snake_body = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_pos = None
food_entity = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.25
min_speed = 0.08
speed = base_speed
snake_entities = []
grid_lines = []
wall_entities = []
game_over_text = None
score_text = None
speed_text = None


def grid_to_world(gx, gy):
    """Convert grid coordinates to world position (centered)."""
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_floor():
    floor = Entity(
        model='plane',
        scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
        position=(0, 0, 0),
        color=FLOOR_COLOR,
        collider='box'
    )
    return floor


def create_grid_lines():
    for i in range(GRID_SIZE + 1):
        # Horizontal lines
        pos_x = (i - GRID_SIZE / 2) * CELL_SIZE
        line = Entity(
            model='cube',
            position=(pos_x, 0.01, 0),
            scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
            color=GRID_LINE_COLOR,
            unlit=True
        )
        grid_lines.append(line)
        # Vertical lines
        line2 = Entity(
            model='cube',
            position=(0, 0.01, pos_x),
            scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
            color=GRID_LINE_COLOR,
            unlit=True
        )
        grid_lines.append(line2)


def create_walls():
    half = GRID_SIZE * CELL_SIZE / 2
    thickness = 0.3
    wall_data = [
        ((0, WALL_HEIGHT / 2, half + thickness / 2), (GRID_SIZE * CELL_SIZE + thickness * 2, WALL_HEIGHT, thickness)),
        ((0, WALL_HEIGHT / 2, -half - thickness / 2), (GRID_SIZE * CELL_SIZE + thickness * 2, WALL_HEIGHT, thickness)),
        ((half + thickness / 2, WALL_HEIGHT / 2, 0), (thickness, WALL_HEIGHT, GRID_SIZE * CELL_SIZE)),
        ((-half - thickness / 2, WALL_HEIGHT / 2, 0), (thickness, WALL_HEIGHT, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, scl in wall_data:
        wall = Entity(
            model='cube',
            position=pos,
            scale=scl,
            color=WALL_COLOR
        )
        wall_entities.append(wall)


def create_snake_segment(gx, gy, is_head=False):
    world_pos = grid_to_world(gx, gy)
    seg = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        color=SNAKE_HEAD_COLOR if is_head else SNAKE_BODY_COLOR
    )
    return seg


def spawn_food():
    global food_pos, food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    world_pos = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=FOOD_COLOR
    )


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


def update_speed_text():
    global speed_text
    if speed_text:
        destroy(speed_text)
    speed_level = int((base_speed - speed) / (base_speed - min_speed) * 10) + 1
    speed_text = Text(
        text=f'Speed: {speed_level}',
        position=(-0.85, 0.38),
        scale=1.5,
        color=color.orange
    )


def show_game_over():
    global game_over_text
    if game_over_text:
        destroy(game_over_text)
    game_over_text = Text(
        text=f'GAME OVER!\nScore: {score}\n\nPress R to restart',
        position=(0, 0),
        scale=3,
        color=color.red,
        origin=(0, 0),
        anchor_v='center'
    )


def end_game():
    global game_over
    game_over = True
    show_game_over()


def init_game():
    global snake_body, snake_direction, next_direction, food_pos
    global food_entity, score, game_over, speed, move_timer
    global snake_entities, game_over_text

    # Clear existing entities
    for ent in snake_entities:
        destroy(ent)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None

    # Reset state
    snake_body = [(10, 10), (9, 10), (8, 10)]
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    speed = base_speed
    move_timer = 0.0

    # Create snake visuals
    for i, (gx, gy) in enumerate(snake_body):
        seg = create_snake_segment(gx, gy, is_head=(i == 0))
        snake_entities.append(seg)

    # Spawn food
    spawn_food()

    # Update UI
    update_score_text()
    update_speed_text()


def get_input_direction():
    global next_direction
    if held_keys['up arrow'] or held_keys['w']:
        new_dir = Vec3(0, 0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = Vec3(0, 0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = Vec3(1, 0, 0)
    else:
        return None

    # Prevent reversing
    if new_dir.x == -snake_direction.x and new_dir.z == -snake_direction.z:
        return None
    return new_dir


def move_snake():
    global snake_body, snake_direction, next_direction, food_pos
    global score, speed, food_entity

    # Get input
    input_dir = get_input_direction()
    if input_dir:
        next_direction = input_dir

    snake_direction = next_direction

    # Calculate new head position
    head_x, head_y = snake_body[0]
    new_x = head_x + int(snake_direction.x)
    new_y = head_y + int(snake_direction.z)

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if (new_x, new_y) in snake_body:
        end_game()
        return

    # Move snake
    snake_body.insert(0, (new_x, new_y))

    # Check food
    ate = False
    if (new_x, new_y) == food_pos:
        score += 1
        ate = True
        update_score_text()
        # Increase speed
        speed = max(min_speed, speed - 0.008)
        update_speed_text()
        spawn_food()

    if not ate:
        snake_body.pop()

    # Update visuals
    for ent in snake_entities:
        destroy(ent)
    snake_entities = []
    for i, (gx, gy) in enumerate(snake_body):
        seg = create_snake_segment(gx, gy, is_head=(i == 0))
        snake_entities.append(seg)


def input(key):
    if key == 'r':
        init_game()


def update(input_time):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0.0
        move_snake()


# Setup scene
EditorCamera(active=False)
window.title = '3D Snake Game'
window.exit_button.visible = False
window.fps_counter.enabled = True

# Camera setup - angled top-down view
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# Create environment
create_floor()
create_grid_lines()
create_walls()

# Initialize game
init_game()

app.run()
