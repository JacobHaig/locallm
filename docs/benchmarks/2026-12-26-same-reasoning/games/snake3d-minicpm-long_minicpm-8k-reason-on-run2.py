import sys
import time
import random
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina()

# --- Constants ---
GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_MIN = -9.5
BOARD_MAX = 9.5
INITIAL_LENGTH = 3
INITIAL_HEAD = (0, 0)  # will center later
INITIAL_DIRECTION = (1, 0)  # right
SPEED_BASE = 5.0  # cells per second
SPEED_INCREMENT = 0.1  # cells per second per score
MAX_SPEED = 20.0

# --- World ---
# Create ground
ground = Entity(model='plane', scale=25, color=color.floor, z=-1)

# Grid cells
grid_cells = []
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        Entity(
            model='cube',
            min_width=0.9,
            min_height=0.2,
            position=(x - 9.5, y - 9.5, 0),
            color=color.rgb(200, 200, 200),
            texture=None
        )

# Camera angle
camera.position = (30, -30, 30)
camera.rotation_y = 45
camera.rotation_x = -20
camera.look_at(Vector(0, 0, 0))

# --- Game State ---
snake_body = []  # list of (x, y), head first
snake_parts = []  # Entity list parallel to snake_body
direction = INITIAL_DIRECTION
next_direction = INITIAL_DIRECTION
score = 0
speed = SPEED_BASE
move_interval = 1.0 / speed
last_move_time = time.time()
game_over = False
restart = False

# Food
food = None
food_pos = None

# Score UI
score_text = Text(text='Score: 0', position=(-0.8, 0.45), scale=1.5, origin=('left', 'bottom'))
speed_text = Text(text='Speed: 5.0', position=(0.8, 0.45), scale=1.5, origin=('right', 'bottom'))
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=2, color=color.red, origin=('center', 'center'), enabled=False)

# Snake initialization
def init_snake():
    global snake_body, snake_parts
    snake_body = []
    length = INITIAL_LENGTH
    # Center the snake at (0,0) with head at (0,0) and body extending in -x direction? 
    # Let's place head at (0,0), neck at (-1,0), tail at (-2,0). Direction right means next head will be (1,0).
    for i in range(length):
        snake_body.append(( -i, 0 ))  # head at (0,0), body to the left
    # Actually head should be at (0,0) and direction (1,0) means moving right. So neck at (-1,0) is behind.
    # We'll set head at (0,0) and body to the left. So snake_body[0] = (0,0), snake_body[1] = (-1,0), etc.
    # But if direction is (1,0), the next head will be (1,0). So the body is at x <= 0.
    # That's fine.
    snake_parts = []
    for i, pos in enumerate(snake_body):
        part = Entity(
            model='cube',
            min_width=0.9,
            min_height=0.9,
            position=(pos[0] - 9.5, pos[1] - 9.5, 0.1),
            color=color.lime,
            texture=None
        )
        snake_parts.append(part)

# Place food randomly on free cell
def spawn_food():
    global food, food_pos
    while True:
        x = random.randint(-9, 9)
        y = random.randint(-9, 9)
        pos = (x, y)
        if pos not in snake_body:
            food_pos = pos
            break
    food = Entity(
        model='cube',
        min_width=0.8,
        min_height=0.8,
        position=(food_pos[0] - 9.5, food_pos[1] - 9.5, 0.5),
        color=color.red,
        texture=None
    )

# Initialize
init_snake()
spawn_food()

# --- Input ---
def input(key):
    global direction, next_direction, game_over, restart
    if game_over:
        if key == 'r' or key == 'r_key':
            restart = True
        return

    if key in ('arrow_up', 'w'):
        next_direction = (0, 1)
    elif key in ('arrow_down', 's'):
        next_direction = (0, -1)
    elif key in ('arrow_left', 'a'):
        next_direction = (-1, 0)
    elif key in ('arrow_right', 'd'):
        next_direction = (1, 0)

    # Prevent reversing into itself
    if not (next_direction[0] == -direction[0] and next_direction[1] == -direction[1]):
        direction = next_direction

# --- Update ---
def update():
    global score, speed, move_interval, last_move_time, game_over, restart, snake_body, snake_parts, food, food_pos
    if restart:
        restart = False
        game_over = False
        score = 0
        speed = SPEED_BASE
        move_interval = 1.0 / speed
        init_snake()
        spawn_food()
        score_text.text = f'Score: {score}'
        speed_text.text = f'Speed: {speed:.1f}'
        game_over_text.enabled = False
        return

    if game_over:
        return

    # Increase speed gradually
    speed = min(MAX_SPEED, SPEED_BASE + score * SPEED_INCREMENT)
    move_interval = 1.0 / speed
    speed_text.text = f'Speed: {speed:.1f}'

    # Move snake
    current_time = time.time()
    if current_time - last_move_time >= move_interval:
        last_move_time = current_time
        # Compute new head
        head_x, head_y = snake_body[0]
        dx, dy = direction
        new_head = (head_x + dx, head_y + dy)

        # Check wall collision
        if not (-9.5 <= new_head[0] <= 9.5 and -9.5 <= new_head[1] <= 9.5):
            game_over = True
            game_over_text.enabled = True
            return

        # Check self collision (excluding tail if it will move)
        eat = (new_head == food_pos)
        if eat:
            # Will grow, so tail stays
            if new_head in snake_body:
                game_over = True
                game_over_text.enabled = True
                return
        else:
            # Tail will be removed, so check all but tail
            if new_head in snake_body[:-1]:
                game_over = True
                game_over_text.enabled = True
                return

        # Update body
        if eat:
            snake_body.insert(0, new_head)
            score += 1
            score_text.text = f'Score: {score}'
            spawn_food()
        else:
            snake_body.insert(0, new_head)
            snake_body.pop()

        # Update parts
        # If grew, we add a new part for the head
        if eat:
            new_part = Entity(
                model='cube',
                min_width=0.9,
                min_height=0.9,
                position=(new_head[0] - 9.5, new_head[1] - 9.5, 0.1),
                color=color.lime,
                texture=None
            )
            snake_parts.insert(0, new_part)
            # Update existing parts to new body positions (skip head, which is new_part)
            for i in range(1, len(snake_body)):
                if i < len(snake_parts):
                    snake_parts[i].position = (snake_body[i][0] - 9.5, snake_body[i][1] - 9.5, 0.1)
        else:
            # No grow: same length, update all parts to new body
            for i in range(len(snake_body)):
                if i < len(snake_parts):
                    snake_parts[i].position = (snake_body[i][0] - 9.5, snake_body[i][1] - 9.5, 0.1)
            # If there are fewer parts (shouldn't happen), remove tail
            if len(snake_parts) > len(snake_body):
                snake_parts.pop()

        # Update food position if needed (already handled in spawn_food)

# --- Restart handling ---
def update():
    global restart
    # ... existing update code ...
    pass

# Start the app
app.run()
