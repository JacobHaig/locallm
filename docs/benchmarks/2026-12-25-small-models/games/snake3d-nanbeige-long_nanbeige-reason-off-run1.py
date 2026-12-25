from ursina import *
from math import sin, cos
import random

# Initialize the game world
app = Ursina()

# Color definitions
BG_COLOR = color.rgb(18, 24, 36)
GRID_COLOR = color.rgb(30, 38, 50)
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
                position=(fx * CELL_SIZE, 0.05, fy * CELL_SIZE),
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

# UI: Score display
score_text = Text(
    text=f"Score: {score}",
    position=(0, 2.2, GRID_SIZE * CELL_SIZE + 1),
    scale=(2, 1),
    color=TEXT_COLOR,
    font="consolas"
)

# UI: Game Over / Restart hint
game_over_text = Text(
    text="",
    position=(0, 2.2, GRID_SIZE * CELL_SIZE + 1),
    scale=(2, 1),
    color=color.rgb(255, 0, 0),
    font="consolas"
)

# Camera setup – angled downward view
camera = Camera(
    position=(GRID_SIZE * CELL_SIZE * 0.9, GRID_SIZE * CELL_SIZE * 0.9, GRID_SIZE * CELL_SIZE * 0.9),
    target=(GRID_SIZE * CELL_SIZE / 2, 0, GRID_SIZE * CELL_SIZE / 2),
    fov=65
)

# Input handling
def update():
    global snake, direction, next_direction, score, game_over, speed

    # Handle key input for direction changes (WASD + arrows)
    if not game_over:
        if keys.left or keys.w:
            if direction != (1, 0):
                next_direction = (-direction[0], direction[1])
        elif keys.right or keys.s:
            if direction != (-1, 0):
                next_direction = (direction[0], -direction[1])
        elif keys.up or keys.a:
            if direction != (0, 1):
                next_direction = (direction[0], -direction[1])
        elif keys.down or keys.d:
            if direction != (0, -1):
                next_direction = (-direction[0], direction[1])

        # Prevent reversing directly into itself
        if next_direction != direction:
            direction = next_direction

        # Move snake step by step
        head_x, head_y = snake[0]
        new_head_x = head_x + direction[0]
        new_head_y = head_y + direction[1]

        # Wall collision check
        if new_head_x < 0 or new_head_x >= GRID_SIZE or new_head_y < 0 or new_head_y >= GRID_SIZE:
            game_over = True
            game_over_text.text = "GAME OVER! Press R to Restart"
            return

        # Self collision check (ignore the tail if not growing)
        body_to_check = snake[:-1] if not (new_head_x == food[0] and new_head_y == food[1]) else snake
        if (new_head_x, new_head_y) in body_to_check:
            game_over = True
            game_over_text.text = "GAME OVER! Press R to Restart"
            return

        # Append new head
        snake.insert(0, (new_head_x, new_head_y))

        # Check food consumption
        if (new_head_x, new_head_y) == food:
            score += 10
            spawn_food()
            # Gradually increase speed
            speed = min(speed + 0.02, 3.0)
            score_text.text = f"Score: {score}"

    # Render snake segments
    for i, seg in enumerate(snake):
        color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR
        segment = Entity(
            position=(seg[0] * CELL_SIZE, 0.0, seg[1] * CELL_SIZE),
            color=color,
            scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
            render_mode=RenderMode.Default
        )

# Event handlers for restart (R key)
def input(key):
    global game_over, snake, direction, next_direction, score, speed
    if key == 'r' and game_over:
        reset_game()

# Start the game
spawn_food()
reset_game()

# Main loop
while True:
    update()
    if game_over:
        # Keep rendering snake frozen at end state
        pass
    food_entity.rotation = (sin(time.delta_time * 0.5) * 0.1, cos(time.delta_time * 0.4) * 0.1)
    score_text.opacity = 1.0
    game_over_text.opacity = 1.0 if game_over else 0.0
