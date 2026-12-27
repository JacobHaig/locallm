from ursina import *
import random

app = UrsinaApplication()

# --- Configuration ---
GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_ORIGIN = -((GRID_SIZE - 1) * CELL_SIZE) / 2  # -9.5
SNAKE_START = GRID_SIZE // 2  # 10

# --- Colors ---
COLOR_WALL = color.rgb(40, 40, 45)
COLOR_GRID = color.rgb(30, 30, 35)
COLOR_SNAKE_HEAD = color.rgb(80, 220, 120)
COLOR_SNAKE_BODY = color.rgb(60, 180, 100)
COLOR_FOOD = color.rgb(230, 70, 70)
COLOR_TEXT = color.rgb(255, 255, 255)

app.connect('localhost')

# --- Game state ---
game_over = False
score = 0
direction = Vec3(0, 0, 0)
next_direction = Vec3(0, 0, 0)
speed = 0.15
move_interval = 0.15
clock = Clock()

# --- Snake representation (list of Vec3 positions) ---
snake = [
    Vec3(SNAKE_START, 0, SNAKE_START),
    Vec3(SNAKE_START, 0, SNAKE_START - 1),
    Vec3(SNAKE_START, 0, SNAKE_START - 2),
]

# --- Entities ---
def build_board():
    # Floor / board base
    base = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
                  color=COLOR_GRID, position=(0, -0.06, 0))
    # Grid lines
    for i in range(GRID_SIZE):
        pos = BOARD_ORIGIN + i * CELL_SIZE
        Entity(model='box', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
               color=color.rgb(60, 60, 70), position=(0, 0.01, pos))
        Entity(model='box', scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
               color=color.rgb(60, 60, 70), position=(pos, 0.01, 0))

def build_snake():
    for segment in snake:
        Entity(model='cube', scale=(CELL_SIZE * 0.9, 0.5, CELL_SIZE * 0.9),
               color=COLOR_SNAKE_BODY, position=(segment.x, 0.25, segment.z))

def build_food():
    food.position = spawn_food()
    Entity(model='cube', scale=(CELL_SIZE * 0.8, 0.5, CELL_SIZE * 0.8),
           color=COLOR_FOOD, position=food.position)

food = Entity()
build_board()
build_snake()
build_food()

# --- Food spawning ---
def spawn_food():
    occupied = set(snake)
    free_cells = [Vec3(x, 0, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if Vec3(x, 0, z) not in occupied]
    if not free_cells:
        return None
    return random.choice(free_cells)

# --- Movement ---
def get_cell(pos):
    return Vec3(int(round(pos.x)), 0, int(round(pos.z)))

def move_snake():
    global direction
    direction = next_direction
    head = snake[0] + direction
    if is_collision(head):
        end_game()
        return
    snake.insert(0, head)
    if food.position is not None and head == food.position:
        score += 1
        speed = min(speed + 0.005, 0.35)
        move_interval = max(move_interval - 0.002, 0.05)
        food.position = spawn_food()
        build_food()
    else:
        snake.pop()

def is_collision(pos):
    # Wall collision
    if not (BOARD_ORIGIN <= pos.x <= BOARD_ORIGIN + (GRID_SIZE - 1) * CELL_SIZE and
            BOARD_ORIGIN <= pos.z <= BOARD_ORIGIN + (GRID_SIZE - 1) * CELL_SIZE):
        return True
    # Self collision (check all but the tail, which will move)
    for segment in snake[:-1]:
        if get_cell(pos) == get_cell(segment):
            return True
    return False

# --- Game over / restart ---
def end_game():
    global game_over
    game_over = True

def restart():
    global game_over, score, direction, next_direction, speed, move_interval
    game_over = False
    score = 0
    direction = Vec3(0, 0, 0)
    next_direction = Vec3(0, 0, 0)
    speed = 0.15
    move_interval = 0.15
    snake = [
        Vec3(SNAKE_START, 0, SNAKE_START),
        Vec3(SNAKE_START, 0, SNAKE_START - 1),
        Vec3(SNAKE_START, 0, SNAKE_START - 2),
    ]
    food.position = spawn_food()
    build_food()
    build_snake()
    update_score_label()

# --- Input ---
def control_direction(dx, dz):
    global next_direction
    # Prevent reversing directly
    if dx == -direction.x and dz == -direction.z:
        return
    if dx != 0:
        next_direction = Vec3(dx, 0, 0)
    elif dz != 0:
        next_direction = Vec3(0, 0, dz)

def input_handler(key):
    if game_over and key == 'r':
        restart()
        return
    if key == 'up' or key == 'w':
        control_direction(0, -1)
    elif key == 'down' or key == 's':
        control_direction(0, 1)
    elif key == 'left' or key == 'a':
        control_direction(-1, 0)
    elif key == 'right' or key == 'd':
        control_direction(1, 0)

# --- Score label ---
score_label = Text(text='Score: 0', origin=(0.5, 0.95), scale=1.5,
                   color=COLOR_TEXT, anchor='top')
info_label = Text(text='Arrow Keys / WASD to move | R to restart',
                  origin=(0.5, 0.85), scale=0.8, color=color.rgb(200, 200, 200),
                  anchor='top')
update_score_label = score_label.set_text

# --- Game over overlay ---
game_over_text = Text(text='GAME OVER', origin=(0.5, 0.6), scale=3,
                      color=color.rgb(255, 80, 80), anchor='center')
game_over_text.enabled = False
restart_hint = Text(text='Press R to restart', origin=(0.5, 0.5), scale=1.5,
                    color=COLOR_TEXT, anchor='center')
restart_hint.enabled = False

# --- Camera ---
camera.position = (0, 22, 22)
camera.look_at((0, 0, 0))

# --- Game loop ---
def update():
    if not game_over:
        if clock.tick(time_scale=1) >= move_interval:
            move_snake()
            build_snake()
    else:
        game_over_text.enabled = True
        restart_hint.enabled = True

app.run()
