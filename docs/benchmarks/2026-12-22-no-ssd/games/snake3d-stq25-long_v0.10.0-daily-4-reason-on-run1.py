from ursina import *
from collections import deque
import random

# ------------------------------------------------------------------ #
#  Settings
# ------------------------------------------------------------------ #
GRID = 20                 # board is GRID x GRID cells
BASE_INTERVAL = 0.16      # seconds per snake step at the start
MIN_INTERVAL = 0.055      # fastest allowed step
FOOD_PER_LEVEL = 3        # apples eaten before the next speed level

UP = (0, 1)
DOWN = (0, -1)
LEFT = (-1, 0)
RIGHT = (1, 0)

HEAD_ROT = {UP: 0, DOWN: 180, LEFT: 270, RIGHT: 90}

KEY_DIRS = {
    'w': UP, 'up': UP, 'up arrow': UP,
    's': DOWN, 'down': DOWN, 'down arrow': DOWN,
    'a': LEFT, 'left': LEFT, 'left arrow': LEFT,
    'd': RIGHT, 'right': RIGHT, 'right arrow': RIGHT,
}

FLOOR_COLOR = color.rgb(45, 52, 70)
LINE_COLOR = color.rgb(100, 112, 140)
WALL_COLOR = color.rgb(95, 106, 132)
HEAD_COLOR = color.rgb(130, 235, 165)
BODY_COLOR = color.rgb(46, 204, 113)

# ------------------------------------------------------------------ #
#  App / camera / lights
# ------------------------------------------------------------------ #
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 20, 30)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 23, -23)     # looking down at the board from an angle
camera.rotation = (45, 0, 0)
camera.fov = 55

DirectionalLight(rotation=(45, -30, 0))

# ------------------------------------------------------------------ #
#  Board
# ------------------------------------------------------------------ #
def cell_to_world(cx, cz, y=0.5):
    """World position of a grid cell (grid is centred on the origin)."""
    return Vec3(cx - GRID / 2 + 0.5, y, cz - GRID / 2 + 0.5)


Entity(model='cube', position=(0, -0.3, 0), scale=(GRID + 1, 0.6, GRID + 1),
       color=FLOOR_COLOR)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', position=(p, 0.02, 0), scale=(0.06, 0.04, GRID), color=LINE_COLOR)
    Entity(model='cube', position=(0, 0.02, p), scale=(GRID, 0.04, 0.06), color=LINE_COLOR)

t, h = 0.6, 1.0
edge = GRID / 2 + 0.5
Entity(model='cube', position=(0, h / 2, -(edge + t / 2)), scale=(GRID + 1 + 2 * t, h, t), color=WALL_COLOR)
Entity(model='cube', position=(0, h / 2, edge + t / 2), scale=(GRID + 1 + 2 * t, h, t), color=WALL_COLOR)
Entity(model='cube', position=(-(edge + t / 2), h / 2, 0), scale=(t, h, GRID + 1), color=WALL_COLOR)
Entity(model='cube', position=(edge + t / 2, h / 2, 0), scale=(t, h, GRID + 1), color=WALL_COLOR)

# ------------------------------------------------------------------ #
#  UI
# ------------------------------------------------------------------ #
score_label = Label(text='SCORE 0', position=(-0.86, 0.44), scale=1.6,
                    color=color.white, parent=camera.ui)
speed_label = Label(text='SPEED 1', position=(0.72, 0.44), scale=1.3,
                    color=color.green, parent=camera.ui)
hint_label = Label(text='ARROWS / WASD - steer        R - restart',
                   position=(0, -0.45), scale=1.0, anchor_x='center',
                   color=color.rgb(150, 160, 180), parent=camera.ui)
over_label = Label(text='', position=(0, 0.03), scale=1.7, anchor_x='center',
                   color=color.orange, parent=camera.ui, visible=False)

# ------------------------------------------------------------------ #
#  Game state
# ------------------------------------------------------------------ #
snake = []          # list of (cx, cz); index 0 is the head
segments = []       # Entity of each snake cell, index 0 is the head
direction = RIGHT
pending = deque()
score = 0
speed_level = 1
move_interval = BASE_INTERVAL
timer = 0.0
game_over_flag = False
food_pos = None

food = Entity(model='cube', scale=0.9, color=color.red)


def add_segment(is_head=False):
    if is_head:
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=HEAD_COLOR)
        Entity(parent=e, model='cube', position=(-0.22, 0.25, 0.46), scale=0.13, color=color.black)
        Entity(parent=e, model='cube', position=(0.22, 0.25, 0.46), scale=0.13, color=color.black)
    else:
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=BODY_COLOR)
    segments.append(e)
    return e


def sync_segments():
    for i, (cx, cz) in enumerate(snake):
        segments[i].position = cell_to_world(cx, cz, 0.6 if i == 0 else 0.5)
    if segments:
        segments[0].rotation_y = HEAD_ROT[direction]


def spawn_food():
    global food_pos
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game('BOARD FULL - YOU WIN!')
        return
    food_pos = random.choice(free)
    food.position = cell_to_world(food_pos[0], food_pos[1], 0.55)


def queue_direction(d):
    last = pending[-1] if pending else direction
    if d == last:                                   # same direction, ignore
        return
    if d[0] == -last[0] and d[1] == -last[1]:       # no 180 degree turns
        return
    if len(pending) < 2:
        pending.append(d)


def end_game(message):
    global game_over_flag
    game_over_flag = True
    over_label.text = '%s\n\nSCORE  %d\n\nPress R to restart' % (message, score)
    over_label.visible = True


def new_game():
    global snake, segments, direction, pending, score, speed_level
    global move_interval, timer, game_over_flag
    for e in segments:
        destroy(e)
    segments = []
    snake = [(12, 10), (11, 10), (10, 10)]
    direction = RIGHT
    pending.clear()
    score = 0
    speed_level = 1
    move_interval = BASE_INTERVAL
    timer = 0.0
    game_over_flag = False
    over_label.visible = False

    add_segment(is_head=True)
    add_segment()
    add_segment()
    sync_segments()
    spawn_food()
    score_label.text = 'SCORE 0'
    speed_label.text = 'SPEED 1'


def step():
    global direction, score, speed_level, move_interval

    if pending:
        direction = pending.popleft()

    hx, hz = snake[0]
    dx, dz = direction
    nx, nz = hx + dx, hz + dz

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game('YOU HIT THE WALL!')
        return

    eating = (nx, nz) == food_pos
    body = snake if eating else snake[:-1]          # tail cell moves away when not eating
    if (nx, nz) in body:
        end_game('YOU BIT YOURSELF!')
        return

    snake.insert(0, (nx, nz))

    if eating:
        score += 1
        speed_level = score // FOOD_PER_LEVEL + 1
        move_interval = max(MIN_INTERVAL, BASE_INTERVAL * (0.92 ** (speed_level - 1)))
        add_segment()                               # the snake grows
        spawn_food()
        food.scale = 1.25
        invoke(setattr, food, 'scale', 0.9, 0.15)
        score_label.text = 'SCORE %d' % score
        speed_label.text = 'SPEED %d' % speed_level
    else:
        snake.pop()

    sync_segments()


# ------------------------------------------------------------------ #
#  Input
# ------------------------------------------------------------------ #
def input(key):
    if key == 'r':
        new_game()
        return
    if key in KEY_DIRS and not game_over_flag:
        queue_direction(KEY_DIRS[key])


# ------------------------------------------------------------------ #
#  Main loop
# ------------------------------------------------------------------ #
def update():
    global timer

    food.rotation_y += 90 * time.dt
    food.rotation_x += 60 * time.dt
    if food_pos is not None:
        food.y = 0.55 + sin(time.real_time * 3) * 0.12

    if game_over_flag:
        return

    timer += time.dt
    while timer >= move_interval:
        timer -= move_interval
        step()
        if game_over_flag:
            break


new_game()
app.run()
