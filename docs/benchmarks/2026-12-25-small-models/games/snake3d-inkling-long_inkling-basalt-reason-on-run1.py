from ursina import *
import random
import math

app = Ursina()

GRID = 20
START_INTERVAL = 0.16
MIN_INTERVAL = 0.06

# ---------- board ----------
border = Entity(model='plane', scale=(GRID + 1.0, 1, GRID + 1.0), color=color.dark_gray, y=-0.05)
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.black, y=0)
for i in range(1, GRID):
    p = i - 10
    Entity(model='cube', color=color.dark_gray, scale=(0.05, 0.02, GRID), position=(p, 0.01, 0))
    Entity(model='cube', color=color.dark_gray, scale=(GRID, 0.02, 0.05), position=(0, 0.01, p))

# ---------- camera ----------
camera.position = (0, 25, -13)
camera.rotation = (-62, 0, 0)

# ---------- HUD ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.85), scale=2.5, color=color.white)
help_text = Text(text='WASD / Arrow keys: steer     R: restart', position=(-0.85, -0.85), scale=1.6, color=color.gray)
game_over_text = Text(text='GAME OVER', position=(0, 0.2), scale=6, color=color.red, visible=False)
game_over_sub = Text(text='Press R to restart', position=(0, -0.05), scale=2, color=color.white, visible=False)

# ---------- food ----------
food = Entity(model='cube', color=color.red, scale=0.55, position=(0, 0.5, 0))

# ---------- game state ----------
state = 'playing'
direction = (1, 0)
pending_dir = (1, 0)
snake = []
snake_entities = []
food_pos = (0, 0)
score = 0
step_timer = 0
step_interval = START_INTERVAL
elapsed = 0

def spawn_food():
    global food_pos
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in snake]
    food_pos = random.choice(free)
    food.position = (food_pos[0] - 9.5, 0.5, food_pos[1] - 9.5)

def sync_entities():
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', color=color.green, scale=0.85))
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for i, e in enumerate(snake_entities):
        e.position = (snake[i][0] - 9.5, 0.45, snake[i][1] - 9.5)
        e.scale = 0.95 if i == 0 else 0.85
        e.color = color.lime if i == 0 else color.green

def set_direction(dx, dz):
    global pending_dir
    if (dx, dz) == (-pending_dir[0], -pending_dir[1]):
        return
    pending_dir = (dx, dz)

def game_over():
    global state
    state = 'over'
    game_over_text.visible = True
    game_over_sub.visible = True

def step_snake():
    global direction, score, step_interval
    direction = pending_dir
    nx = snake[0][0] + direction[0]
    nz = snake[0][1] + direction[1]
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return
    growing = (nx, nz) == food_pos
    occupied = snake if growing else snake[:-1]
    if (nx, nz) in occupied:
        game_over()
        return
    snake.insert(0, (nx, nz))
    if growing:
        score += 1
        score_text.text = 'Score: ' + str(score)
        step_interval = max(MIN_INTERVAL, step_interval - 0.01)
        spawn_food()
    else:
        snake.pop()
    sync_entities()

def reset_game():
    global direction, pending_dir, snake, score, step_timer, step_interval, state
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    step_timer = 0
    step_interval = START_INTERVAL
    state = 'playing'
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    game_over_sub.visible = False
    spawn_food()
    sync_entities()

def on_key_press(key):
    if key == 'r':
        reset_game()
        return
    if state != 'playing':
        return
    if key in ('left arrow', 'a'):
        set_direction(-1, 0)
    elif key in ('right arrow', 'd'):
        set_direction(1, 0)
    elif key in ('up arrow', 'w'):
        set_direction(0, 1)
    elif key in ('down arrow', 's'):
        set_direction(0, -1)

def update():
    global step_timer, elapsed
    elapsed += time.dt
    if state == 'playing':
        step_timer += time.dt
        if step_timer >= step_interval:
            step_timer = 0
            step_snake()
    food.rotation_y += time.dt * 3
    food.y = 0.5 + math.sin(elapsed * 5) * 0.12

reset_game()
app.run()
