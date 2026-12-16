from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# Colors
SNAKE_HEAD_COLOR = color.lime
SNAKE_BODY_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.gray
FLOOR_COLOR = color.dark_gray

# Game state variables
snake_body = []
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_pos = None
food_entity = None
score = 0
game_over = False
base_speed = 0.15
current_speed = base_speed
min_speed = 0.05
speed_increment = 0.003
move_timer = 0
snake_segments = []
game_over_text = None
score_text = None
wall_entities = []
floor_entity = None

def grid_to_world(gx, gy):
    """Convert grid coordinates to world position."""
    return Vec3(gx - HALF + 0.5, 0.5, gy - HALF + 0.5)

def create_floor():
    e = Entity(
        model='cube',
        scale=(GRID_SIZE, 0.1, GRID_SIZE),
        y=-0.05,
        color=color.dark_gray,
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE)
    )
    return e

def create_walls():
    walls = []
    # North wall
    walls.append(Entity(model='cube', position=(0, 0.5, -HALF), scale=(GRID_SIZE + 1, 1, 0.5), color=color.gray))
    # South wall
    walls.append(Entity(model='cube', position=(0, 0.5, HALF), scale=(GRID_SIZE + 1, 1, 0.5), color=color.gray))
    # West wall
    walls.append(Entity(model='cube', position=(-HALF, 0.5, 0), scale=(0.5, 1, GRID_SIZE + 1), color=color.gray))
    # East wall
    walls.append(Entity(model='cube', position=(HALF, 0.5, 0), scale=(0.5, 1, GRID_SIZE + 1), color=color.gray))
    return walls

def create_grid_lines():
    """Create subtle grid lines on the floor."""
    for i in range(GRID_SIZE + 1):
        pos = i - HALF
        # Horizontal lines
        Entity(model='cube', position=(0, 0.01, pos), scale=(GRID_SIZE, 0.01, 0.02), color=color(60, 60, 60))
        # Vertical lines
        Entity(model='cube', position=(pos, 0.01, 0), scale=(0.02, 0.01, GRID_SIZE), color=color(60, 60, 60))

def spawn_food():
    global food_pos, food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    world_pos = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(0.8, 0.8, 0.8),
        color=FOOD_COLOR
    )

def init_game():
    global snake_body, direction, next_direction, score, game_over
    global current_speed, food_pos, food_entity, game_over_text, score_text
    global snake_segments

    # Clear existing snake segments
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None

    if score_text:
        destroy(score_text)
        score_text = None

    # Initialize snake at center
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_body = [
        (start_x, start_y),
        (start_x - 1, start_y),
        (start_x - 2, start_y)
    ]

    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    current_speed = base_speed

    # Create snake entities
    for i, (gx, gy) in enumerate(snake_body):
        world_pos = grid_to_world(gx, gy)
        if i == 0:
            seg = Entity(model='cube', position=world_pos, scale=(0.9, 0.9, 0.9), color=SNAKE_HEAD_COLOR)
        else:
            seg = Entity(model='cube', position=world_pos, scale=(0.85, 0.85, 0.85), color=SNAKE_BODY_COLOR)
        snake_segments.append(seg)

    # Spawn food
    spawn_food()

    # Create score text
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )

def update_score_text():
    global score_text
    if score_text:
        score_text.text = f'Score: {score}'

def show_game_over():
    global game_over_text
    game_over_text = Text(
        text=f'GAME OVER\nScore: {score}\n\nPress R to restart',
        position=(0, 0),
        anchor='center',
        scale=3,
        color=color.red,
        origin=(-0.5, 0.5)
    )

def check_collision(gx, gy):
    """Check if position is out of bounds or hits the snake body."""
    # Wall collision
    if gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE:
        return True
    # Self collision (skip the tail which will move away, unless growing)
    # We check against all segments except the last one (tail will move)
    for i in range(len(snake_body) - 1):
        if snake_body[i] == (gx, gy):
            return True
    return False

def game_step():
    global snake_body, direction, next_direction, score, game_over, current_speed
    global food_pos, food_entity

    if game_over:
        return

    # Update direction
    direction = next_direction

    # Calculate new head position
    head = snake_body[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    # Check collision
    if check_collision(new_head[0], new_head[1]):
        game_over = True
        show_game_over()
        return

    # Check if eating food
    eating = (new_head == food_pos)

    # Insert new head
    snake_body.insert(0, new_head)

    if not eating:
        # Remove tail
        snake_body.pop()
    else:
        # Increase score
        score += 1
        update_score_text()
        # Increase speed
        current_speed = max(min_speed, current_speed - speed_increment)
        # Spawn new food
        spawn_food()

    # Update visual positions
    for i, (gx, gy) in enumerate(snake_body):
        world_pos = grid_to_world(gx, gy)
        if i < len(snake_segments):
            snake_segments[i].position = world_pos
            if i == 0:
                snake_segments[i].color = SNAKE_HEAD_COLOR
                snake_segments[i].scale = (0.9, 0.9, 0.9)
            else:
                snake_segments[i].color = SNAKE_BODY_COLOR
                snake_segments[i].scale = (0.85, 0.85, 0.85)

    # If snake grew, add new segment entity
    if len(snake_body) > len(snake_segments):
        gx, gy = snake_body[-1]
        world_pos = grid_to_world(gx, gy)
        seg = Entity(model='cube', position=world_pos, scale=(0.85, 0.85, 0.85), color=SNAKE_BODY_COLOR)
        snake_segments.append(seg)

def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, 1):  # Can't reverse
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)

def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        game_step()

# Setup scene
window.title = '3D Snake'
window.color = color(30, 30, 30)
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera setup - looking down at an angle
camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

# Create environment
floor_entity = create_floor()
wall_entities = create_walls()
create_grid_lines()

# Initialize game
init_game()

app.run()
