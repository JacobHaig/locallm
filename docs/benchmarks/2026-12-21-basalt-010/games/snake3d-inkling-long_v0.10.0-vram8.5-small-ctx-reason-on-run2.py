from ursina import *
import random

# ---------- config ----------
GRID = 20
BASE_STEP = 0.22      # seconds per move at start
MIN_STEP = 0.07       # fastest possible
SPEED_UP = 0.008      # seconds shaved off per food

app = Ursina()

window.title = 'Snake'
window.color = color.rgb(0.05, 0.06, 0.05)
camera.position = (0, 26, 17)
camera.look_at(0, 0, 0)
camera.fov = 55

# ---------- board ----------
Entity(model='plane', scale=(20.6, 20.6), color=color.rgb(0.13, 0.15, 0.13))

grid_line = color.rgb(0.27, 0.31, 0.27)
for i in range(1, GRID):
    p = i - 10
    Entity(model='cube', color=grid_line, position=(0, 0.01, p), scale=(20, 0.02, 0.05))
    Entity(model='cube', color=grid_line, position=(p, 0.01, 0), scale=(0.05, 0.02, 20))

wall_color = color.rgb(0.95, 0.78, 0.22)
Entity(model='cube', color=wall_color, position=(0, 0.25, -10.2), scale=(21.0, 0.5, 0.35))
Entity(model='cube', color=wall_color, position=(0, 0.25, 10.2), scale=(21.0, 0.5, 0.35))
Entity(model='cube', color=wall_color, position=(-10.2, 0.25, 0), scale=(0.35, 0.5, 21.0))
Entity(model='cube', color=wall_color, position=(10.2, 0.25, 0), scale=(0.35, 0.5, 21.0))

# ---------- UI ----------
score_text = Text(text='Score: 0', origin=(0, 0), position=(-0.70, 0.42),
                  scale=2, color=color.white, always_screen=True)
game_over_text = Text(text='', origin=(0, 0), position=(0, 0.05),
                      scale=2.5, color=color.red, always_screen=True)
game_over_text.enabled = False

food_entity = Entity(model='cube', color=color.red, scale=(0.7, 0.7, 0.7))

# ---------- state ----------
snake = []
snake_entities = []
food = None
direction = (0, -1)      # (col_dx, row_dy); (0,-1) = screen up
input_queue = []
score = 0
step_time = BASE_STEP
step_timer = 0.0
game_over = False

def cell_to_world(col, row):
    return col - 9.5, row - 9.5

def update_score():
    score_text.text = 'Score: ' + str(score)

def end_game(reason):
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER - ' + reason + ' (press R)'
    game_over_text.enabled = True

def spawn_food():
    global food
    occupied = set(snake)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    if not free:
        food = None
        food_entity.enabled = False
        end_game('board full - you win!')
        return
    food = random.choice(free)
    x, z = cell_to_world(food[0], food[1])
    food_entity.position = (x, 0.4, z)
    food_entity.enabled = True

def sync_entities():
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube'))
    for i, (c, r) in enumerate(snake):
        e = snake_entities[i]
        x, z = cell_to_world(c, r)
        e.position = (x, 0.4, z)
        if i == 0:
            e.color = color.rgb(0.45, 1.0, 0.45)
            e.scale = (0.9, 0.9, 0.9)
        else:
            e.color = color.rgb(0.12, 0.72, 0.22)
            e.scale = (0.8, 0.8, 0.8)

def reset():
    global snake, direction, input_queue, score, step_time, step_timer, game_over, food
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    input_queue = []
    score = 0
    step_time = BASE_STEP
    step_timer = 0.0
    game_over = False
    update_score()
    game_over_text.enabled = False
    spawn_food()
    sync_entities()

def tick():
    global direction, score, step_time
    if input_queue:
        direction = input_queue.pop(0)
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game('you hit the wall')
        return
    eating = (nx, ny) == food
    body = snake if eating else snake[:-1]
    if (nx, ny) in body:
        end_game('you bit yourself')
        return
    snake.insert(0, (nx, ny))
    if eating:
        score += 1
        step_time = max(MIN_STEP, BASE_STEP - score * SPEED_UP)
        update_score()
        spawn_food()
    else:
        snake.pop()
    sync_entities()

def key_down(key):
    k = key.lower()
    if k == 'r':
        reset()
        return
    if game_over:
        return
    d = None
    if k in ('up', 'arrowup', 'w'): d = (0, -1)
    elif k in ('down', 'arrowdown', 's'): d = (0, 1)
    elif k in ('left', 'arrowleft', 'a'): d = (-1, 0)
    elif k in ('right', 'arrowright', 'd'): d = (1, 0)
    if d is None:
        return
    last = input_queue[-1] if input_queue else direction
    if d == (-last[0], -last[1]):
        return
    if input_queue and input_queue[-1] == d:
        return
    if len(input_queue) < 3:
        input_queue.append(d)

def update():
    if food_entity.enabled:
        food_entity.rotation_y += time.dt * 120
    if game_over:
        return
    step_timer += time.dt
    if step_timer >= step_time:
        step_timer = 0.0
        tick()

reset()

app.run()
