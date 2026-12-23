from ursina import *
import random
import time as _time
from math import sin

# ---------------- config ----------------
GRID = 20                 # 20 x 20 board
START_INTERVAL = 0.25     # seconds per step (slowest)
MIN_INTERVAL = 0.08       # seconds per step (fastest)
SPEED_GAIN = 0.006        # interval reduction per food eaten

HEAD_COLOR = (150, 255, 120)
BODY_COLOR = (55, 185, 90)
DEAD_COLOR = (230, 70, 70)

# ---------------- app / scene ----------------
app = Ursina()
window.title = '3D Snake   |   Arrows / WASD to steer,  R to restart'
try:
    window.exit_button.visible = False
    window.fps_counter.enabled = False
except Exception:
    pass

scene.background_color = (24, 26, 33)

DirectionalLight(rotation=(55, -25, 0))
try:
    AmbientLight(color=(0.28, 0.28, 0.33))
except Exception:
    pass

center = (GRID - 1) / 2.0

# board
Entity(model='plane', scale=(GRID, 1, GRID), position=(center, 0, center),
       color=(45, 90, 58), double_sided=True)

# grid lines
for i in range(GRID + 1):
    Entity(model='cube', scale=(GRID, 0.02, 0.06), position=(center, 0.03, i - 0.5),
           color=(78, 136, 94))
    Entity(model='cube', scale=(0.06, 0.02, GRID), position=(i - 0.5, 0.03, center),
           color=(78, 136, 94))

# walls
for scale, pos in (
    ((GRID + 2, 1, 0.6), (center, 0.5, -1.0)),
    ((GRID + 2, 1, 0.6), (center, 0.5, GRID)),
    ((0.6, 1, GRID + 2), (-1.0, 0.5, center)),
    ((0.6, 1, GRID + 2), (GRID, 0.5, center)),
):
    Entity(model='cube', scale=scale, position=pos, color=(72, 74, 88))

# camera looking down at an angle
camera.position = (center, 25, -7)
camera.rotation = (62, 0, 0)
camera.fov = 60

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.44), scale=2, color=(255, 255, 255))
speed_text = Text(text='', position=(0.85, 0.44), scale=1.4, color=(200, 225, 205), origin=(0, 0))
status_text = Text(text='', position=(0, 0.06), scale=3.5, origin=(0, 0), color=(255, 95, 95))
hint_text = Text(text='Arrow keys / WASD  =  steer      R  =  restart',
                 position=(-0.85, -0.45), scale=1.2, color=(175, 175, 185))

# ---------------- game objects ----------------
food_entity = Entity(model='cube', scale=0.85, color=color.red)

snake = []
snake_entities = []
food = None
alive = True
score = 0
direction = (0, 1)
next_direction = (0, 1)
move_interval = START_INTERVAL
last_move_time = 0.0
last_frame_time = _time.time()


def add_segment(pos):
    """Append a snake cell (list order: head first)."""
    snake.append(pos)
    idx = len(snake) - 1
    e = Entity(model='cube', scale=0.92, position=(pos[0], 0.5, pos[1]),
               color=HEAD_COLOR if idx == 0 else BODY_COLOR)
    snake_entities.append(e)


def random_food():
    """Random free cell, or None if the board is full."""
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    return random.choice(free) if free else None


def set_food(pos):
    global food
    food = pos
    if food is None:
        food_entity.enabled = False
    else:
        food_entity.enabled = True
        food_entity.position = (food[0], 0.5, food[1])


def reset():
    global alive, score, direction, next_direction
    global move_interval, last_move_time
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake.clear()

    alive = True
    score = 0
    direction = (0, 1)
    next_direction = (0, 1)
    move_interval = START_INTERVAL

    x = GRID // 2
    z = GRID // 2
    add_segment((x, z))          # head
    add_segment((x, z - 1))      # body behind the head
    add_segment((x, z - 2))

    set_food(random_food())
    status_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    last_move_time = _time.time()


def game_over(message):
    global alive
    alive = False
    status_text.text = message + '   —   press R to restart'
    for e in snake_entities:
        e.color = DEAD_COLOR


def step():
    global alive, score, direction, next_direction, move_interval

    direction = next_direction
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall or self collision (the tail cell frees up if we don't eat)
    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake[:-1]:
        game_over('GAME OVER  (crash)')
        return

    old_head = snake_entities[0]
    old_head.color = BODY_COLOR

    # new head
    snake.insert(0, (nx, nz))
    snake_entities.insert(0, Entity(model='cube', scale=0.96,
                                    position=(nx, 0.5, nz), color=HEAD_COLOR))

    if (nx, nz) == food:
        score += 1
        score_text.text = 'Score: %d' % score
        move_interval = max(MIN_INTERVAL, START_INTERVAL - score * SPEED_GAIN)
        speed_text.text = 'Speed: %.1f' % (START_INTERVAL / move_interval)
        set_food(random_food())
        if food is None:
            game_over('YOU WIN!  Board is full')
            return
    else:
        snake.pop()
        destroy(snake_entities.pop())


# ---------------- input ----------------
def input(key):
    global next_direction
    if key == 'r':
        reset()
        return
    if key == 'escape':
        application.quit()
        return
    if not alive:
        return

    d = None
    if key in ('up arrow', 'w'):
        d = (0, 1)
    elif key in ('down arrow', 's'):
        d = (0, -1)
    elif key in ('left arrow', 'a'):
        d = (-1, 0)
    elif key in ('right arrow', 'd'):
        d = (1, 0)

    if d is not None and not (d[0] == -next_direction[0] and d[1] == -next_direction[1]):
        next_direction = d


# ---------------- main loop ----------------
def update():
    global last_frame_time
    now = _time.time()
    dt = now - last_frame_time
    last_frame_time = now

    if food is not None:
        food_entity.rotation_y += 120 * dt
        food_entity.y = 0.5 + 0.12 * sin(now * 4)

    if alive and (now - last_move_time) >= move_interval:
        last_move_time = now
        step()


reset()
app.run()
