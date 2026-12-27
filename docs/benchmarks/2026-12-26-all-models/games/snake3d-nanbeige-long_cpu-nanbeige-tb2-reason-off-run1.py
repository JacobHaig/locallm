from ursina import *
from math import sin, cos
import random

# Initialize the game world
app = Ursina()

# Color definitions
BG_COLOR = color.rgb(18, 24, 36)
GRID_COLOR = color.rgb(30, 38, 52)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 100)
SNAKE_BODY_COLOR = color.rgb(0, 160, 80)
FOOD_COLOR = color.rgb(255, 80, 80)
GRID_LINE_COLOR = color.rgb(40, 50, 70)
TEXT_COLOR = color.rgb(255, 255, 255)

# Board configuration
GRID_SIZE = 20
CELL_SIZE = 1.0

# Game state
snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]  # start center
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
speed = 1.0
game_over = False

# Pre-create grid tiles for performance
grid_tiles = []
for y in range(GRID_SIZE):
    for x in range(GRID_SIZE):
        tile = Entity(
            position=(x * CELL_SIZE, 0, y * CELL_SIZE),
            color=GRID_COLOR,
            scale=(CELL_SIZE, CELL_SIZE, CELL_SIZE),
            render_mode=RenderMode.BehindEntities
        )
        grid_tiles.append(tile)

# Food entity
food_entity = None

def spawn_food():
    """Spawn a food cube at a random free cell."""
    occupied = {
        (snake[i][0], snake[i][1]) for i in range(len(snake))
    }
    while True:
        fx = random.randint(0, GRID_SIZE - 1)
        fy = random.randint(0, GRID_SIZE - 1)
        if (fx, fy) not in occupied:
            food = (fx, fy)
            food_entity = Entity(
                position=(fx * CELL_SIZE, 0.2, fy * CELL_SIZE),
                color=FOOD_COLOR,
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                render_mode=RenderMode.Default
            )
            break

def reset_game():
    global snake, direction, next_direction, score, game_over, speed
    snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = 1.0
    spawn_food()

# Update function
def update():
    global snake, direction, next_direction, score, speed, game_over

    if game_over:
        return

    # Gradually increase speed (capped)
    speed = min(speed + 0.02, 3.0)

    # Apply queued direction (prevents 180° instant turns)
    direction = next_direction

    # Compute next snake head position
    head_x, head_y = snake[0]
    new_head_x = head_x + direction[0]
    new_head_y = head_y + direction[1]

    # Wall collision check
    if new_head_x < 0 or new_head_x >= GRID_SIZE or new_head_y < 0 or new_head_y >= GRID_SIZE:
        game_over = True
        return

    # Self collision check (skip checking against the very next tail cell if growing)
    body_to_check = snake[:-1] if len(snake) > 1 else snake
    for seg in body_to_check:
        if new_head_x == seg[0] and new_head_y == seg[1]:
            game_over = True
            return

    # Move snake
    snake.insert(0, (new_head_x, new_head_y))

    # Grow / eat logic
    if food is not None and (new_head_x, new_head_y) == food:
        score += 1
        spawn_food()
    else:
        snake.pop()  # shrink if no food eaten

    # Update visual entities for snake
    for i, seg in enumerate(snake):
        body_entity = Entity(
            position=(seg[0] * CELL_SIZE, 0, seg[1] * CELL_SIZE),
            color=SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR,
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            render_mode=RenderMode.Default
        )
        # Store entity references for optional scaling
        snake_entities.append(body_entity)

# Camera setup – angled downward view
camera = Entity(
    position=(GRID_SIZE * CELL_SIZE / 2, GRID_SIZE * CELL_SIZE * 0.9, GRID_SIZE * CELL_SIZE / 2),
    rotation=(0, 0, -0.6),
    far_plane=1000
)

# UI: Score display
score_text = Text(
    text=f"Score: {score}",
    position=(GRID_SIZE * CELL_SIZE / 2, GRID_SIZE * CELL_SIZE * 0.95, GRID_SIZE * CELL_SIZE / 2),
    scale=2.0,
    color=TEXT_COLOR,
    font="consolas"
)

# Game over overlay
game_over_text = Text(
    text="GAME OVER",
    position=(GRID_SIZE * CELL_SIZE / 2, GRID_SIZE * CELL_SIZE * 0.95, GRID_SIZE * CELL_SIZE / 2),
    scale=3.0,
    color=color.rgb(255, 50, 50),
    font="consolas"
)

# Instructions text
instructions = Text(
    text="Use Arrow Keys / WASD to steer · R to restart",
    position=(GRID_SIZE * CELL_SIZE / 2, -1, GRID_SIZE * CELL_SIZE / 2),
    scale=1.2,
    color=color.rgb(180, 180, 200),
    font="consolas"
)

# Initialize entities list for snake visuals
snake_entities = []

# Input handling
def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == "r":
            reset_game()
        return

    if key in ("up", "w"):
        next_direction = (0, 1)
    elif key in ("down", "s"):
        next_direction = (0, -1)
    elif key in ("left", "a"):
        next_direction = (-1, 0)
    elif key in ("right", "d"):
        next_direction = (1, 0)

# Start the game
reset_game()
spawn_food()

# Main loop
while True:
    update()
    input(key)
    score_text.text = f"Score: {score}"
    if game_over:
        game_over_text.text = f"Game Over · Score: {score}"
    else:
        game_over_text.text = ""
