from ursina import *
import random

GRID = 20
CELL = 1.0
BOARD_SIZE = GRID * CELL

# Colors
SNAKE_COLOR = color.rgb(0.2, 0.9, 0.3)
HEAD_COLOR = color.rgb(0.1, 0.7, 0.2)
FOOD_COLOR = color.rgb(0.95, 0.2, 0.2)
WALL_COLOR = color.rgb(0.15, 0.15, 0.2)
FLOOR_COLOR = color.rgb(0.12, 0.18, 0.12)

# State
snake = []  # list of (x, y) grid coords, head first
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
food_cube = None
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.25
base_interval = 0.25
min_interval = 0.08

def grid_to_world(gx, gy):
    return ((gx - GRID / 2 + 0.5) * CELL, 0.5, (gy - GRID / 2 + 0.5) * CELL)

def spawn_food():
    global food_pos, food_cube
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        return
    food_pos = random.choice(free)
    wx, wy, wz = grid_to_world(*food_pos)
    if food_cube:
        destroy(food_cube)
    food_cube = Cube(position=(wx, wy, wz), scale=(0.7, 0.7, 0.7), color=FOOD_COLOR)
    food_cube.name = "food"

def reset_game():
    global snake, direction, pending_direction, score, game_over, move_timer, move_interval
    snake = [(GRID // 2, GRID // 2)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = base_interval
    for e in scene.children:
        if e.name.startswith("snake"):
            destroy(e)
    spawn_food()
    update_snake_visuals()

def update_snake_visuals():
    # Remove old snake cubes
    for e in list(scene.children):
        if e.name.startswith("snake"):
            destroy(e)
    for i, (gx, gy) in enumerate(snake):
        wx, wy, wz = grid_to_world(gx, gy)
        c = Cube(position=(wx, wy, wz), scale=(0.9, 0.9, 0.9),
                 color=HEAD_COLOR if i == 0 else SNAKE_COLOR)
        c.name = f"snake_{i}"

def step():
    global direction, snake, score, move_interval, game_over
    if game_over:
        return
    direction = pending_direction
    head_x, head_y = snake[0]
    new_head = (head_x + direction[0], head_y + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        return

    # Self collision (check against body; tail will move unless eating)
    eating = (new_head == food_pos)
    body_to_check = snake if not eating else snake
    # If not eating, tail cell is vacated, so don't count last segment
    check_body = snake[:-1] if not eating else snake
    if new_head in check_body:
        game_over = True
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        # Speed up gradually
        move_interval = max(min_interval, move_interval * 0.97)
        spawn_food()
    else:
        snake.pop()

    update_snake_visuals()

def input(key):
    global pending_direction, game_over
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    # Prevent reversing into itself
    if key in ('right', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)
    elif key in ('left', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('up', 'w'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('down', 's'):
        if direction != (0, 1):
            pending_direction = (0, -1)

def update():
    global move_timer
    if not game_over:
        move_timer += dt
        if move_timer >= move_interval:
            move_timer = 0.0
            step()

    # HUD
    if game_over:
        hud.text = f"GAME OVER! Score: {score}\nPress R to restart"
    else:
        hud.text = f"Score: {score}"

# Setup scene
app = Ursina()
editor_camera = False

camera.position = (0, 18, 14)
camera.look_at((0, 0, 0))
camera.rotation = (45, 0, 0)

# Floor
floor = Cube(position=(0, -0.5, 0), scale=(BOARD_SIZE + 2, 1, BOARD_SIZE + 2), color=FLOOR_COLOR)
floor.name = "floor"

# Walls
wall_thickness = 1.0
wall_height = 1.0
half = BOARD_SIZE / 2 + wall_thickness / 2
walls = [
    ((0, wall_height / 2, -half), (BOARD_SIZE + 2 * wall_thickness, wall_height, wall_thickness)),
    ((0, wall_height / 2, half), (BOARD_SIZE + 2 * wall_thickness, wall_height, wall_thickness)),
    ((-half, wall_height / 2, 0), (wall_thickness, wall_height, BOARD_SIZE + 2 * wall_thickness)),
    ((half, wall_height / 2, 0), (wall_thickness, wall_height, BOARD_SIZE + 2 * wall_thickness)),
]
for pos, scale in walls:
    w = Cube(position=pos, scale=scale, color=WALL_COLOR)
    w.name = "wall"

# HUD
hud = Text(text="Score: 0", position=(0.5, 0.45), scale=1.5, origin=(0.5, 0.5), alignment='center')
hud.color = color.white

reset_game()

app.run()
