from ursina import *
import random
from math import sin

GRID = 20
BASE_INTERVAL = 0.25
MIN_INTERVAL = 0.08
SPEEDUP = 0.004

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# Camera looking down at an angle
camera.position = (0, 22, 18)
camera.rotation = (52, 0, 0)

# Light
DirectionalLight(y=1, rotation=(50, -30, 0), shadows=True, color=color.color(0, 0, 0.8))

# Board (checkerboard)
floor = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.from_hex('#3a6b3a'), y=-0.5)

# Walls
for pos, scl in [((0, 0, -GRID / 2), (GRID + 0.5, 1, 0.5)),
                 ((0, 0, GRID / 2), (GRID + 0.5, 1, 0.5)),
                 ((-GRID / 2, 0, 0), (0.5, 1, GRID + 0.5)),
                 ((GRID / 2, 0, 0), (0.5, 1, GRID + 0.5))]:
    Entity(model='cube', position=pos, scale=scl, color=color.gray(0.6), y=0)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
over_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red)
over_text.enabled = False

# Game state
snake = []        # list of (x, z) grid coords, head first
segments = []     # entities parallel to snake, head first
food = None
food_pos = None
direction = Vec2(1, 0)
pending_dir = Vec2(1, 0)
score = 0
interval = BASE_INTERVAL
timer = 0.0
game_over = False


def to_world(g):
    return (g[0] - GRID / 2 + 0.5, 0, g[1] - GRID / 2 + 0.5)


def add_segment(g, front=False, head=False):
    e = Entity(model='cube', scale=0.9, position=to_world(g),
               color=color.lime if head else color.green)
    if front:
        segments.insert(0, e)
    else:
        segments.append(e)
    return e


def spawn_food():
    global food, food_pos, game_over
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if food:
        food.destroy()
        food = None
    if not free:
        end_game(True)
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=(food_pos[0] - GRID / 2 + 0.5,
                 0.2, food_pos[1] - GRID / 2 + 0.5), color=color.red)


def reset_game():
    global snake, segments, food, food_pos, direction, pending_dir
    global score, interval, timer, game_over
    for e in segments:
        e.destroy()
    if food:
        food.destroy()
    segments = []
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    for i, g in enumerate(snake):
        add_segment(g, head=(i == 0))
    direction = Vec2(1, 0)
    pending_dir = Vec2(1, 0)
    score = 0
    interval = BASE_INTERVAL
    timer = 0.0
    game_over = False
    over_text.enabled = False
    spawn_food()
    score_text.text = 'Score: 0'


def end_game(win=False):
    global game_over
    game_over = True
    over_text.text = 'YOU WIN!\nPress R to restart' if win else 'GAME OVER\nPress R to restart'
    over_text.enabled = True


def step():
    global snake, direction, score, interval, game_over
    direction = pending_dir
    head = snake[0]
    new = (head[0] + int(direction.x), head[1] + int(direction.y))
    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID) or new in snake:
        end_game()
        return
    snake.insert(0, new)
    add_segment(new, front=True, head=True)
    if len(segments) > 1:
        segments[1].color = color.green
    if new == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_INTERVAL, interval - SPEEDUP)
        spawn_food()
    else:
        snake.pop()
        segments.pop().destroy()


def set_dir(dx, dz):
    global pending_dir
    if game_over:
        return
    if dx == -direction.x and dz == -direction.y:
        return  # no 180-degree turns
    pending_dir = Vec2(dx, dz)


def input(key):
    if key in ('up arrow', 'w'):
        set_dir(0, -1)
    elif key in ('down arrow', 's'):
        set_dir(0, 1)
    elif key in ('left arrow', 'a'):
        set_dir(-1, 0)
    elif key in ('right arrow', 'd'):
        set_dir(1, 0)
    elif key == 'r':
        reset_game()


def update():
    global timer
    if food:
        food.rotation_y += 90 * time.dt
        food.y = 0.25 + 0.1 * sin(time.time() * 5)
    if not game_over:
        timer += time.dt
        if timer >= interval:
            timer = 0
            step()


reset_game()
app.run()
