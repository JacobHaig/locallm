from ursina import *
import random

GRID = 20
HALF = GRID // 2

def wp(cell):
    return Vec3(cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 20, 28)

# --- Camera looking down at an angle ---
camera.position = (0, 20, 17)
camera.rotation_x = 55
camera.fov = 55

# --- Checkerboard floor ---
for x in range(GRID):
    for y in range(GRID):
        c = color.rgb(52, 74, 58) if (x + y) % 2 == 0 else color.rgb(42, 62, 48)
        Entity(model='cube', scale=(0.98, 0.1, 0.98),
               position=(x - HALF + 0.5, 0.05, y - HALF + 0.5), color=c)

# --- Border walls ---
wc = color.rgb(110, 90, 150)
Entity(model='cube', scale=(GRID + 0.8, 1.2, 0.4), position=(0, 0.6, -HALF - 0.2), color=wc)
Entity(model='cube', scale=(GRID + 0.8, 1.2, 0.4), position=(0, 0.6, HALF + 0.2), color=wc)
Entity(model='cube', scale=(0.4, 1.2, GRID + 0.8), position=(-HALF - 0.2, 0.6, 0), color=wc)
Entity(model='cube', scale=(0.4, 1.2, GRID + 0.8), position=(HALF + 0.2, 0.6, 0), color=wc)

# --- UI ---
score_text = Text(text='', position=(-0.85, 0.45), scale=1.8, color=color.white)
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=2.2, color=color.red)

# --- Game state ---
snake = []          # list of Entities, head first
cells = []          # list of (x, y) grid coords, head first
direction = Vec2(1, 0)
food = None
food_pos = None
score = 0
alive = True
step_interval = 0.2
timer = 0.0

def end_game(msg):
    global alive
    alive = False
    game_over_text.text = msg + '\nPress R to restart'

def spawn_food():
    global food, food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in cells]
    if not free:
        end_game('You win! The board is full!')
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=wp(food_pos) + Vec3(0, 0.2, 0), color=color.red)

def reset():
    global snake, cells, direction, food, food_pos, score, alive, step_interval, timer
    for e in snake:
        destroy(e)
    if food:
        destroy(food)
    snake = []
    cells = [(9, 9), (8, 9), (7, 9)]
    for i, cell in enumerate(cells):
        col = color.rgb(130, 235, 130) if i == 0 else color.rgb(60, 180, 90)
        snake.append(Entity(model='cube', scale=0.95 if i == 0 else 0.9,
                            position=wp(cell), color=col))
    direction = Vec2(1, 0)
    score = 0
    alive = True
    step_interval = 0.2
    timer = 0.0
    food = None
    food_pos = None
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    spawn_food()

def step():
    global cells, direction, score, step_interval
    nx = cells[0][0] + int(direction.x)
    ny = cells[0][1] + int(direction.y)
    eating = (nx, ny) == food_pos
    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game('You hit the wall!')
        return
    # self collision (tail cell frees up when not eating)
    body = cells if eating else cells[:-1]
    if (nx, ny) in body:
        end_game('You bit yourself!')
        return
    # move
    head = Entity(model='cube', scale=0.95, position=wp((nx, ny)), color=color.rgb(130, 235, 130))
    snake.insert(0, head)
    cells.insert(0, (nx, ny))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_interval = max(0.07, 0.2 - score * 0.004)  # gradual speed-up
        if food:
            destroy(food)
        spawn_food()
    else:
        tail = snake.pop()
        cells.pop()
        destroy(tail)

def update():
    global direction
    if not alive:
        if held_keys['r']:
            reset()
        return
    # steering: arrows + WASD
    new_dir = direction
    if held_keys['up arrow'] or held_keys['w']:
        new_dir = Vec2(0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = Vec2(0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = Vec2(-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = Vec2(1, 0)
    if new_dir != -direction:
        direction = new_dir
    # step-by-step movement
    timer += time.dt
    while timer >= step_interval and alive:
        timer -= step_interval
        step()
    # spin the food for flair
    if food and alive:
        food.rotation_y += time.dt * 120
        food.rotation_x += time.dt * 60

reset()
app.run()
