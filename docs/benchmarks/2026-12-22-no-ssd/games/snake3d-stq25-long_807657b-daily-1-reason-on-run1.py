from ursina import *
from random import choice
import math

# ------------------------------------------------------------------ settings
GRID = 20                      # 20 x 20 cells
HALF = (GRID - 1) / 2.0
START_LENGTH = 3
BASE_SPEED = 5.0               # cells per second
SPEED_PER_FOOD = 0.18          # speed gain per food eaten
MAX_SPEED = 13.0

# ------------------------------------------------------------------ app / camera
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 17, 24)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -20)
camera.rotation = (50, 0, 0)
camera.fov = 60

# ------------------------------------------------------------------ board
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.02, 0),
               color=color.rgb(38, 76, 50), double_sided=True)

grid_color = color.rgb(70, 115, 85)
for i in range(1, GRID):
    off = i - GRID / 2.0
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(off, 0.01, 0), color=grid_color)
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.01, off), color=grid_color)

wall_color = color.rgb(130, 150, 180)
edge = GRID / 2.0 + 0.2
Entity(model='cube', scale=(GRID + 0.8, 0.9, 0.4), position=(0, 0.45, -edge), color=wall_color)
Entity(model='cube', scale=(GRID + 0.8, 0.9, 0.4), position=(0, 0.45,  edge), color=wall_color)
Entity(model='cube', scale=(0.4, 0.9, GRID + 0.8), position=(-edge, 0.45, 0), color=wall_color)
Entity(model='cube', scale=(0.4, 0.9, GRID + 0.8), position=( edge, 0.45, 0), color=wall_color)

# ------------------------------------------------------------------ food
food = Entity(model='cube', scale=0.8, color=color.rgb(255, 170, 40), y=0.5)

# ------------------------------------------------------------------ UI
score_text = Text(text='Score: 0', font='Consola', scale=2, color=color.white,
                  position=(-0.85, 0.42), anchor_x='left', alignment_x='left',
                  alignment_y='center')
over_text = Text(text='', font='Consola', scale=3, color=color.rgb(255, 90, 90),
                 position=(0, 0.05), anchor_x='center', alignment_x='center',
                 alignment_y='center', enabled=False)
hint_text = Text(text='Arrow keys / WASD to steer        R to restart', font='Consola',
                 scale=1.3, color=color.gray, position=(0, -0.45),
                 anchor_x='center', alignment_x='center', alignment_y='center')

# ------------------------------------------------------------------ helpers
def cell_to_world(cell):
    x, z = cell
    return Vec3(x - HALF, 0.5, z - HALF)

def body_color(t):
    a = (80, 215, 115)
    b = (18, 105, 70)
    return color.rgb(int(a[0] + (b[0] - a[0]) * t),
                     int(a[1] + (b[1] - a[1]) * t),
                     int(a[2] + (b[2] - a[2]) * t))

# ------------------------------------------------------------------ state
snake_cells = []
snake_entities = []
direction = Vec3(1, 0, 0)
turn_queue = []
food_cell = (0, 0)
score = 0
speed = BASE_SPEED
alive = True
move_timer = 0.0

# ------------------------------------------------------------------ game logic
def spawn_food():
    global food_cell
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        game_over(True)
        return
    food_cell = choice(free)
    food.position = cell_to_world(food_cell)

def sync_snake():
    while len(snake_entities) < len(snake_cells):
        snake_entities.append(Entity(model='cube', y=0.5, scale=(0.85, 0.85, 0.85)))
    while len(snake_entities) > len(snake_cells):
        destroy(snake_entities.pop())
    n = len(snake_cells)
    for i, entity in enumerate(snake_entities):
        entity.position = cell_to_world(snake_cells[i])
        if i == 0:
            entity.color = color.rgb(240, 95, 95)
            entity.scale = (0.95, 0.95, 0.95)
        else:
            entity.color = body_color(i / max(n - 1, 1))
            entity.scale = (0.85, 0.85, 0.85)

def game_over(win=False):
    global alive
    if not alive:
        return
    alive = False
    over_text.text = 'YOU WIN!' if win else 'GAME OVER'
    over_text.enabled = True

def reset():
    global snake_cells, snake_entities, direction, turn_queue, food_cell
    global score, speed, alive, move_timer
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_cells = [(GRID // 2 + 2 - i, GRID // 2) for i in range(START_LENGTH)]
    direction = Vec3(1, 0, 0)
    turn_queue = []
    score = 0
    speed = BASE_SPEED
    alive = True
    move_timer = 0.0
    over_text.enabled = False
    score_text.text = 'Score: 0'
    sync_snake()
    spawn_food()

def queue_turn(new_dir):
    last = turn_queue[-1] if turn_queue else direction
    if new_dir == last:
        return
    if new_dir + last == Vec3(0, 0, 0):   # direct reverse, ignored
        return
    if len(turn_queue) < 2:
        turn_queue.append(new_dir)

def step():
    global direction, score, speed, move_timer
    if turn_queue:
        direction = turn_queue.pop(0)

    head = snake_cells[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return

    eating = (new_head == food_cell)
    body = snake_cells if eating else snake_cells[:-1]
    if new_head in body:
        game_over()
        return

    snake_cells.insert(0, new_head)

    if eating:
        score += 1
        speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_PER_FOOD)
        score_text.text = 'Score: {}'.format(score)
        spawn_food()
    else:
        snake_cells.pop()

    sync_snake()

# ------------------------------------------------------------------ input
def input(key):
    if key == 'r':
        reset()
        return
    if not alive:
        return
    if key in ('up arrow', 'w'):
        queue_turn(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        queue_turn(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        queue_turn(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        queue_turn(Vec3(1, 0, 0))

# ------------------------------------------------------------------ main loop
def update():
    global move_timer
    food.rotation_y += time.dt * 70
    s = 0.8 + 0.08 * math.sin(time.time() * 5.0)
    food.scale = (s, s, s)

    if not alive:
        return

    move_timer += time.dt
    interval = 1.0 / speed
    steps = 0
    while move_timer >= interval and alive and steps < 4:
        move_timer -= interval
        step()
        steps += 1

# ------------------------------------------------------------------ go
reset()
app.run()
