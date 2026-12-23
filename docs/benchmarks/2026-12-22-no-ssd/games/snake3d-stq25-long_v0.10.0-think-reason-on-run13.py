from ursina import *
import random

# ---------------------------------------------------------------- config
GRID = 20                      # board is GRID x GRID cells
OFF = (GRID - 1) / 2.0         # so the grid is centered on the origin
BASE_INTERVAL = 0.20           # seconds per step at start
MIN_INTERVAL = 0.07
SPEEDUP = 0.006                # interval reduction per food eaten

def grid_pos(x, z):
    """World position of a grid cell (x, z)."""
    return Vec3(x - OFF, 0.5, z - OFF)

# ---------------------------------------------------------------- ursina app
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)

# ---------------------------------------------------------------- board
Entity(model='plane', scale=(GRID, 1, GRID),
       texture_scale=(GRID, GRID), color=color.dark_gray)

wall_color = color.rgb(60, 60, 90)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, -OFF - 1), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5,  OFF + 1), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(-OFF - 1, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 1), position=( OFF + 1, 0.5, 0), color=wall_color)

# ---------------------------------------------------------------- UI
score_text = Text('', position=(-0.85, 0.45), scale=1.6, color=color.white)
speed_text = Text('', position=(-0.85, 0.38), scale=1.2, color=color.gray)
over_text = Text('', origin=(0, 0), scale=2.5, color=color.red)
hint_text = Text('Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.1, color=color.light_gray)

# ---------------------------------------------------------------- game state
snake = []            # list of (x, z), head first
segments = []         # cube entity for each snake cell
food_pos = None
food = None
direction = Vec3(0, 1)
pending = Vec3(0, 1)
interval = BASE_INTERVAL
score = 0
alive = True
last_step = time()

def spawn_food():
    global food_pos, food
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake]
    if not free:
        win_text.text = 'You win!'
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.9, color=color.red)
    food.position = grid_pos(*food_pos)

def reset():
    global snake, segments, direction, pending, interval, score, alive
    for e in segments:
        destroy(e)
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2, GRID // 2 - 1),
             (GRID // 2, GRID // 2 - 2)]
    direction = Vec3(0, 1)
    pending = Vec3(0, 1)
    interval = BASE_INTERVAL
    score = 0
    alive = True
    over_text.text = ''
    segments = []
    for i, (x, z) in enumerate(snake):
        c = color.green if i == 0 else color.green.darken(i * 0.03)
        segments.append(Entity(model='cube', scale=0.9, color=c,
                               position=grid_pos(x, z)))
    spawn_food()
    update_ui()

def update_ui():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {BASE_INTERVAL / interval:.1f}x'

def game_over():
    global alive
    alive = False
    over_text.text = 'GAME OVER\npress R to restart'

def step():
    global direction, pending, snake, segments, interval, score, food_pos

    direction = pending
    head = snake[0] + direction

    # wall collision
    if head.x < 0 or head.x >= GRID or head.z < 0 or head.z >= GRID:
        game_over()
        return

    # self collision (tail cell is vacated this step unless we grow)
    body = snake[:-1] if head != food_pos else snake
    if head in body:
        game_over()
        return

    snake.insert(0, head)

    if head == food_pos:
        score += 1
        interval = max(MIN_INTERVAL, interval - SPEEDUP)
        segments.append(Entity(model='cube', scale=0.9,
                               color=color.green.darken(len(snake) * 0.03)))
        spawn_food()
    else:
        destroy(segments.pop())

    for i, (x, z) in enumerate(snake):
        segments[i].position = grid_pos(x, z)

    update_ui()

# ---------------------------------------------------------------- input
def input(key):
    global pending
    if key in ('up arrow', 'w'):
        new = Vec3(0, 1)
    elif key in ('down arrow', 's'):
        new = Vec3(0, -1)
    elif key in ('left arrow', 'a'):
        new = Vec3(-1, 0)
    elif key in ('right arrow', 'd'):
        new = Vec3(1, 0)
    else:
        return
    if len(snake) > 1 and new == -direction:
        return                       # ignore 180° reversal
    pending = new

def on_key_release(key):
    pass

# keep R restartable even after game over
def input_r(key):
    if key == 'r':
        reset()

app.input_handler = None  # ensure built-in input() runs

def update():
    global last_step
    if not alive:
        return
    if time() - last_step >= interval:
        last_step = time()
        step()

# patch input so R also restarts
_original_input = input
def input(key):
    if key == 'r':
        reset()
        return
    _original_input(key)

reset()
app.run()
