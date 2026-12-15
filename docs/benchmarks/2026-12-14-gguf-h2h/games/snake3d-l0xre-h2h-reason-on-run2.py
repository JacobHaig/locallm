from ursina import *
import random

GRID = 20
HALF = GRID // 2
BASE_SPEED = 5.0     # cells per second at start
MAX_SPEED = 13.0     # hard cap on speed

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# --- camera: angled top-down view ---
camera.position = (0, 26, 26)
camera.rotation_x = 45
camera.fov = 55

# --- board ---
Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       color=color.rgb(35, 65, 40), double_sided=True)
Entity(model='plane', scale=(GRID, 1, GRID), wireframe=True,
       color=color.rgb(90, 140, 95), subdivisions=GRID, position=(0, 0.02, 0))

# --- walls ---
WALL_COLOR = color.rgb(100, 100, 115)
T = 0.6
def add_wall(pos, scale):
    return Entity(model='cube', color=WALL_COLOR, position=pos, scale=scale)

add_wall((0, T / 2,  HALF + T / 2), (GRID + 2 * T, T, T))
add_wall((0, T / 2, -HALF - T / 2), (GRID + 2 * T, T, T))
add_wall(( HALF + T / 2, T / 2, 0), (T, T, GRID + 2 * T))
add_wall((-HALF - T / 2, T / 2, 0), (T, T, GRID + 2 * T))

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
Text(text='WASD / Arrow keys to steer   |   R to restart',
     position=(-0.5, -0.45), origin=(0, 0.5), scale=1.0, color=color.gray)
game_over_text = Text(text='', position=(0, 0.15), origin=(0.5, 0.5),
                      scale=2.2, color=color.red)

# --- game state ---
snake = []          # list of (x, z) grid cells, head first
segments = []       # matching cube entities
direction = (0, -1)
pending_dir = (0, -1)
score = 0
speed = BASE_SPEED
game_over = False
acc = 0.0
food = None

HEAD_COLOR = color.lime
BODY_COLOR = color.green

def to_world(cell):
    x, z = cell
    return Vec3(x - HALF + 0.5, 0.5, z - HALF + 0.5)

def make_segment(cell, head=False):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                  color=HEAD_COLOR if head else BODY_COLOR,
                  position=to_world(cell))

def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        end_game()
        return
    cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.gold)
    food.position = to_world(cell) + Vec3(0, 0.2, 0)
    food.cell = cell

def reset():
    global snake, segments, direction, pending_dir, score, speed
    global game_over, acc, food
    for e in segments:
        destroy(e)
    segments = []
    if food is not None:
        destroy(food)
    food = None
    snake = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    pending_dir = (0, -1)
    score = 0
    speed = BASE_SPEED
    game_over = False
    acc = 0.0
    for i, cell in enumerate(snake):
        segments.append(make_segment(cell, head=(i == 0)))
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    spawn_food()

def end_game():
    global game_over
    game_over = True
    if segments:
        segments[0].color = color.red
    game_over_text.text = 'GAME OVER\nPress R to restart'

def step():
    global direction, pending_dir, score, speed, game_over
    direction = pending_dir
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]
    new_head = (nx, nz)

    out_of_bounds = not (0 <= nx < GRID and 0 <= nz < GRID)
    hits_self = new_head in snake[:-1]  # tail cell vacates, so allow it
    if out_of_bounds or hits_self:
        end_game()
        return

    snake.insert(0, new_head)
    segments.insert(0, make_segment(new_head, head=True))
    if len(segments) > 1:
        segments[1].color = BODY_COLOR

    eaten = food is not None and new_head == food.cell
    if eaten:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, BASE_SPEED + score * 0.4)
        spawn_food()
    else:
        snake.pop()
        destroy(segments.pop())

def update():
    global acc, game_over
    if food is not None:
        food.rotation_y += time.dt * 120
    if game_over:
        return
    acc += time.dt
    interval = 1.0 / speed
    steps = 0
    while acc >= interval and not game_over and steps < 5:
        acc -= interval
        step()
        steps += 1

def input(key):
    global pending_dir
    dirs = {
        'w': (0, -1), 'up arrow': (0, -1),
        's': (0, 1),  'down arrow': (0, 1),
        'a': (-1, 0), 'left arrow': (-1, 0),
        'd': (1, 0),  'right arrow': (1, 0),
    }
    if key in dirs:
        d = dirs[key]
        # forbid direct 180-degree reversal
        if (d[0] + direction[0], d[1] + direction[1]) != (0, 0):
            pending_dir = d
    elif key == 'r':
        reset()

reset()
app.run()
