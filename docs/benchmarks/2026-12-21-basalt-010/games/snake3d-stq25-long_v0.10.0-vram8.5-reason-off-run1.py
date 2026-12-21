from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.2
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

app = Ursina()

window.title = '3D Snake'
window.color = color.rgb(20, 20, 40)
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera setup - angled view of the grid
camera.position = (0, 22, -18)
camera.rotation = (40, 0, 0)

# Grid offset so the board is centered at origin
GRID_OFFSET = GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2

def grid_to_world(x, y):
    """Convert grid coordinates to world position."""
    wx = (x - GRID_OFFSET) * CELL_SIZE
    wz = (y - GRID_OFFSET) * CELL_SIZE
    return Vec3(wx, 0.5, wz)

# Floor / arena
floor = Entity(
    model='plane',
    texture='white_cube',
    color=color.rgb(30, 80, 30),
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, 0, 0),
    collider='box'
)

# Grid lines
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        color=color.rgb(50, 120, 50),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0)
    )
    Entity(
        model='cube',
        color=color.rgb(50, 120, 50),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, offset)
    )

# Wall borders
wall_color = color.rgb(100, 100, 100)
half = GRID_SIZE * CELL_SIZE / 2
wall_height = 1.0

Entity(model='cube', color=wall_color, scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), position=(0, wall_height / 2, half + 0.1))
Entity(model='cube', color=wall_color, scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), position=(0, wall_height / 2, -half - 0.1))
Entity(model='cube', color=wall_color, scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(half + 0.1, wall_height / 2, 0))
Entity(model='cube', color=wall_color, scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(-half - 0.1, wall_height / 2, 0))

# Score display
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor_center=True)
restart_text = Text(text='', position=(0, -0.15), scale=1.5, color=color.yellow, anchor_center=True)

# Game state variables
snake_segments = []
direction = (1, 0)  # moving right
next_direction = (1, 0)
food_entity = None
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
speed_level = 1
move_interval = INITIAL_SPEED
pending_directions = []


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        # Win condition - board is full
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    world_pos = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        color=color.rgb(255, 50, 50),
        scale=(0.8, 0.8, 0.8),
        position=world_pos
    )
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level, move_interval
    global pending_directions, food_entity

    game_over = False
    score = 0
    speed_level = 1
    move_interval = INITIAL_SPEED
    pending_directions = []
    direction = (1, 0)
    next_direction = (1, 0)
    move_timer = 0

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'

    # Clear existing snake
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    # Start snake in the middle, 3 segments long
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gy = start_y
        world_pos = grid_to_world(gx, gy)
        seg = Entity(
            model='cube',
            color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
            scale=(0.9, 0.9, 0.9),
            position=world_pos
        )
        snake_segments.append((gx, gy))

    # Update head color
    if snake_segments:
        head_world = grid_to_world(snake_segments[0][0], snake_segments[0][1])
        # The first entity created is the head
        # We need to track entities separately
    # Rebuild with entity tracking
    destroy_all_snake_entities()
    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)

    for i in range(3):
        gx = start_x - i
        gy = start_y
        world_pos = grid_to_world(gx, gy)
        c = color.rgb(0, 255, 0) if i == 0 else color.rgb(0, 180, 0)
        seg_entity = Entity(
            model='cube',
            color=c,
            scale=(0.9, 0.9, 0.9),
            position=world_pos
        )
        snake_segments.append((gx, gy))

    spawn_food()


def destroy_all_snake_entities():
    """Destroy all snake segment entities."""
    for seg in snake_segments:
        pass
    # We'll track entities in a separate list
    pass


# Better approach: track entities
snake_entities = []


def init_game_v2():
    global snake_segments, snake_entities, direction, next_direction, score
    global game_over, move_timer, current_speed, speed_level, move_interval
    global pending_directions, food_entity

    game_over = False
    score = 0
    speed_level = 1
    move_interval = INITIAL_SPEED
    pending_directions = []
    direction = (1, 0)
    next_direction = (1, 0)
    move_timer = 0

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'

    for ent in snake_entities:
        destroy(ent)
    snake_entities = []
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gy = start_y
        world_pos = grid_to_world(gx, gy)
        c = color.rgb(0, 255, 0) if i == 0 else color.rgb(0, 180, 0)
        ent = Entity(
            model='cube',
            color=c,
            scale=(0.9, 0.9, 0.9),
            position=world_pos
        )
        snake_entities.append(ent)
        snake_segments.append((gx, gy))

    spawn_food()


def spawn_food_v2():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    world_pos = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        color=color.rgb(255, 50, 50),
        scale=(0.8, 0.8, 0.8),
        position=world_pos
    )
    food_entity.rotation_y = 45


def game_step():
    global direction, next_direction, score, game_over, move_interval, speed_level
    global pending_directions

    # Apply queued direction
    if pending_directions:
        next_direction = pending_directions.pop(0)

    direction = next_direction

    # Calculate new head position
    head_x, head_y = snake_segments[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        trigger_game_over()
        return

    # Check self collision (exclude tail if not eating)
    new_pos = (new_x, new_y)
    will_eat = (new_pos == food_pos)

    # If not eating, the tail will move, so exclude last segment
    check_segments = snake_segments[:-1] if not will_eat else snake_segments
    if new_pos in check_segments:
        trigger_game_over()
        return

    # Move snake
    world_pos = grid_to_world(new_x, new_y)

    # Add new head entity
    head_ent = Entity(
        model='cube',
        color=color.rgb(0, 255, 0),
        scale=(0.9, 0.9, 0.9),
        position=world_pos
    )
    snake_entities.insert(0, head_ent)
    snake_segments.insert(0, (new_x, new_y))

    if will_eat:
        score += 1
        score_text.text = f'Score: {score}'

        # Increase speed
        if score % 3 == 0:
            speed_level += 1
            move_interval = max(MIN_SPEED, INITIAL_SPEED - speed_level * SPEED_INCREMENT)
            speed_text.text = f'Speed: {speed_level}'

        spawn_food_v2()
    else:
        # Remove tail
        tail_pos = snake_segments.pop()
        tail_ent = snake_entities.pop()
        destroy(tail_ent)

    # Update segment colors (head bright, body gradient)
    for i, ent in enumerate(snake_entities):
        if i == 0:
            ent.color = color.rgb(0, 255, 0)
        else:
            g = max(100, 200 - i * 5)
            ent.color = color.rgb(0, g, 0)


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def input(key):
    global pending_directions, next_direction

    if key == 'r':
        init_game_v2()
        return

    if game_over:
        return

    # Prevent reversing direction
    last_dir = pending_directions[-1] if pending_directions else direction

    if key in ('up arrow', 'w'):
        if last_dir != (0, 1):
            pending_directions.append((0, -1))
    elif key in ('down arrow', 's'):
        if last_dir != (0, -1):
            pending_directions.append((0, 1))
    elif key in ('left arrow', 'a'):
        if last_dir != (1, 0):
            pending_directions.append((-1, 0))
    elif key in ('right arrow', 'd'):
        if last_dir != (-1, 0):
            pending_directions.append((1, 0))


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        game_step()

    # Animate food
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


# Initialize and run
init_game_v2()
app.run()
