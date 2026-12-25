from ursina import *
from ursina.prefabs import FirstPersonController
import random
import time
import math

app = Ursina()

GRID_SIZE = 20
CELL = 1.0

window.title = "3D Snake Game"
window.size = (900, 600)

# --- Camera (looks down at an angle) ---
camera = Camera()
camera.position = (0, 20, 18)
camera.rotation_x = -55

# --- Colors ---
C = {
    'board': color.rgb(25, 28, 35),
    'board_line': color.rgb(60, 70, 90),
    'snake': color.rgb(120, 230, 90),
    'food': color.rgb(235, 70, 70),
}

# --- Board / floor ---
texture = Image(width=GRID_SIZE, height=GRID_SIZE)
px = texture.image
for y in range(GRID_SIZE):
    for x in range(GRID_SIZE):
        px[y, x] = color.rgb(30 + (35 if (x + y) % 2 == 0 else 0),
                           33 + (38 if (x + y) % 2 == 0 else 0), 42)
floor = Entity(model='plane', texture=texture, scale=(GRID_SIZE, GRID_SIZE),
               y=-0.02, shadow=False)

# Border frame around the board
border = Entity(model='box', color=C['board_line'], scale=(GRID_SIZE + 0.4, 0.4, GRID_SIZE + 0.4), y=-0.02)

# --- Game state ---
snake = []            # Entity cubes
snake_positions = []  # list of (x, z) integer coordinates (head first)
direction = Vector3(0, 0, -1)
next_direction = Vector3(0, 0, -1)
food = None
food_pos = None
score = 0
speed = 0.15          # seconds per step
game_over = False
last_move_time = 0
game_over_label = None

food = Entity(model='box', color=C['food'], scale=(CELL * 0.9, CELL, CELL),
              position=(GRID_SIZE // 2, 0.2, GRID_SIZE // 2))

# --- Setup ---
def spawn_food():
    global food, food_pos
    while True:
        x = random.randint(0, GRID_SIZE - 1)
        z = random.randint(0, GRID_SIZE - 1)
        if (x, z) not in snake_positions:
            food_pos = (x, z)
            food.position = (x + CELL / 2, 0.2, z + CELL / 2)
            return

def setup_game():
    global snake, snake_positions, direction, next_direction, food, food_pos, \
           score, speed, game_over, last_move_time, game_over_label
    for block in snake:
        destroy(block)
    snake = []
    snake_positions = []
    food = None
    food_pos = None
    score = 0
    speed = 0.15
    game_over = False
    if game_over_label is not None:
        destroy(game_over_label)
        game_over_label = None

    sx = GRID_SIZE // 2
    sz = GRID_SIZE // 2
    for i in range(3):
        block = Entity(model='box', color=C['snake'], scale=(CELL * 0.9, CELL, CELL))
        snake.append(block)
    snake_positions.append((sx, sz))
    snake_positions.append((sx - 1, sz))
    snake_positions.append((sx - 2, sz))

    direction = Vector3(0, 0, -1)
    next_direction = Vector3(0, 0, -1)

    spawn_food()

setup_game()

# --- Game over banner ---
def show_game_over():
    global game_over_label, game_over
    game_over = True
    if game_over_label is not None:
        destroy(game_over_label)
    game_over_label = Entity(parent=camera, model='plane', color=color.black, scale=(22, 9))
    label = Text(text='GAME OVER\n\nScore: ' + str(score) + '\n\nPress R to restart',
                 origin=(0, 0), scale=(3, 1.5),
                 position=(-5.5, 4.0, -3), color=color.yellow)
    label.parent = game_over_label
    label.rotation_x = -89

# --- Score display ---
def show_score():
    Text(text='Score: ' + str(score), origin=(0.55, 0.92), scale=(1.6, 0.55),
         position=(20, 20, -2), color=color.white)

show_score()

# --- Main loop ---
def update():
    global direction, next_direction, speed, food, food_pos, score, game_over, last_move_time

    if game_over:
        return

    # Direction input (arrow keys + WASD)
    if held_keys['up'] or held_keys['w']:
        if next_direction.z < 0:
            next_direction = Vector3(0, 0, -1)
    elif held_keys['down'] or held_keys['s']:
        if next_direction.z > 0:
            next_direction = Vector3(0, 0, 1)
    elif held_keys['left'] or held_keys['a']:
        if next_direction.x > 0:
            next_direction = Vector3(-1, 0, 0)
    elif held_keys['right'] or held_keys['d']:
        if next_direction.x < 0:
            next_direction = Vector3(1, 0, 0)

    # Restart
    if held_keys['r'] and game_over:
        setup_game()

    # Move step on a timer (speed increases as score grows)
    if time.perf_counter() - last_move_time < speed:
        return
    last_move_time = time.perf_counter()

    direction = next_direction

    # New head position
    hx = snake_positions[0][0] + direction.x
    hz = snake_positions[0][1] + direction.z

    # Wall collision
    if hx < 0 or hx >= GRID_SIZE or hz < 0 or hz >= GRID_SIZE:
        show_game_over()
        return

    # Self collision
    eating = (hx, hz) == food_pos
    body = snake_positions[1:] if eating else snake_positions[1:-1]  # tail vacates unless eating
    if (hx, hz) in body:
        show_game_over()
        return

    # Advance the snake
    snake_positions.insert(0, (hx, hz))
    if not eating:
        snake_positions.pop()

    # Reposition cubes
    for i, block in enumerate(snake):
        px = hx - i * direction.x + CELL / 2
        pz = hz - i * direction.z + CELL / 2
        block.position = Vector3(px, 0, pz)

    # Eat food
    if eating:
        score += 1
        if food is not None:
            destroy(food)
            food = None
        speed = max(0.04, speed - score * 0.006)  # gradual speed-up
        spawn_food()

    # Face blocks along the movement direction
    for block in snake:
        if direction == Vector3(1, 0, 0):
            block.rotation_y = 90
        elif direction == Vector3(-1, 0, 0):
            block.rotation_y = -90
        elif direction == Vector3(0, 0, 1):
            block.rotation_y = 180
        # direction == Vector3(0,0,-1): no rotation needed (default faces -z)

    show_score()

app.run()
