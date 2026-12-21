from ursina import *
import random
import math

GRID = 20
HALF = GRID / 2
BASE_INTERVAL = 0.24
MIN_INTERVAL = 0.07

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# ---------- camera looking down at an angle ----------
camera.position = (0, 22, -20)
camera.rotation_x = math.degrees(math.atan2(22, 20))

# ---------- board ----------
Entity(model='cube', scale=(GRID + 1, 0.2, GRID + 1), y=-0.15, color=color.rgb(35, 40, 55))

# grid lines
for i in range(GRID + 1):
    p = -HALF + i
    Entity(model='cube', scale=(0.03, 0.02, GRID), x=p, y=0.0, color=color.rgb(60, 70, 95))
    Entity(model='cube', scale=(GRID, 0.02, 0.03), z=p, y=0.0, color=color.rgb(60, 70, 95))

# walls
wall_col = color.rgb(100, 110, 150)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.5, z=-HALF - 0.25, color=wall_col)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.5, z=HALF + 0.25, color=wall_col)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.5, x=-HALF - 0.25, color=wall_col)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.5, x=HALF + 0.25, color=wall_col)

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer', position=(-0.85, -0.46), scale=1.4, color=color.gray)
gameover_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0), position=(0, 0),
                     scale=2.6, color=color.red, enabled=False)

# ---------- state ----------
snake = []
segments = []
food = None
food_pos = None
direction = (1, 0)
target_dir = (1, 0)
score = 0
alive = True
move_timer = 0.0
interval = BASE_INTERVAL


def cell_pos(x, z):
    return Vec3(x - HALF + 0.5, 0.5, z - HALF + 0.5)


def make_segment(x, z):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9), position=cell_pos(x, z), color=color.green)


def spawn_food():
    global food, food_pos
    if food is not None:
        destroy(food)
        food = None
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=cell_pos(*food_pos), color=color.red)


def recolor():
    for i, e in enumerate(segments):
        e.color = color.lime if i == 0 else color.green


def reset():
    global snake, segments, direction, target_dir, score, alive, interval, move_timer, food, food_pos
    for e in segments:
        destroy(e)
    segments = []
    if food is not None:
        destroy(food)
        food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = target_dir = (1, 0)
    score = 0
    alive = True
    interval = BASE_INTERVAL
    move_timer = 0.0
    gameover_text.enabled = False
    for x, z in snake:
        segments.append(make_segment(x, z))
    recolor()
    spawn_food()
    score_text.text = f'Score: {score}'


def end_game():
    global alive
    alive = False
    gameover_text.enabled = True


def step():
    global direction, target_dir, score, interval
    direction = target_dir
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    eats = ((nx, nz) == food_pos)
    body = snake if eats else snake[:-1]

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
        end_game()
        return

    snake.insert(0, (nx, nz))
    segments.insert(0, make_segment(nx, nz))

    if eats:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_INTERVAL, BASE_INTERVAL - score * 0.006)
        spawn_food()
    else:
        snake.pop()
        destroy(segments.pop())

    recolor()


def input(key):
    global target_dir
    if key == 'r' and not alive:
        reset()
        return
    if not alive:
        return
    dirs = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs:
        new = dirs[key]
        if new[0] != -direction[0] or new[1] != -direction[1]:
            target_dir = new


def update():
    global move_timer
    if food is not None:
        food.rotation_y += time.timeScale * 120
        food.y = 0.5 + abs(math.sin(time.time() * 4)) * 0.25
    if not alive:
        return
    move_timer += time.deltaTime
    if move_timer >= interval:
        move_timer = 0.0
        step()


reset()
app.run()
