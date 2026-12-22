import math
import random
from ursina import Ursina, Entity, Text, Line, Vec3, color, time, lerp, application, DirectionalLight

GRID = 20
HALF = GRID / 2.0
STEP_START = 0.18
STEP_MIN = 0.05
SPEED_UP = 0.93

app = Ursina(title='Snake', borderless=False)

camera.position = (0, 18, -14)
camera.look_at(Vec3(0, 0, 2))

ambient_light = color.rgba(150, 150, 150, 1)
directional_light = DirectionalLight(rotation=(50, -30, 0))

# ---------- Board ----------
board = Entity(model='plane', scale=(GRID, GRID), color=color.rgb(30, 34, 44))

grid_color = color.rgb(58, 63, 78)
for i in range(GRID + 1):
    x = i - HALF
    Line(start=(x, 0.02, -HALF), end=(x, 0.02, HALF), color=grid_color)
    Line(start=(-HALF, 0.02, x), end=(HALF, 0.02, x), color=grid_color)

wall_color = color.rgb(95, 105, 135)
Entity(model='cube', scale=(GRID + 1.2, 1.2, 0.6), position=(0, 0.6, HALF + 0.3), color=wall_color)
Entity(model='cube', scale=(GRID + 1.2, 1.2, 0.6), position=(0, 0.6, -HALF - 0.3), color=wall_color)
Entity(model='cube', scale=(0.6, 1.2, GRID + 1.2), position=(HALF + 0.3, 0.6, 0), color=wall_color)
Entity(model='cube', scale=(0.6, 1.2, GRID + 1.2), position=(-HALF - 0.3, 0.6, 0), color=wall_color)

# ---------- Food ----------
food = Entity(model='cube', scale=0.65, color=color.rgb(255, 85, 115))

# ---------- Text ----------
title_text = Text(text='S N A K E', position=(0, 0.46), scale=2.5, color=color.white)
score_text = Text(text='Score: 0', position=(-0.86, 0.44), scale=1.8, color=color.rgb(180, 255, 180))
hint_text = Text(text='Arrows / WASD to steer   |   R to restart', position=(0, -0.46), scale=1.1, color=color.rgb(160, 160, 170))
gameover_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3.5, color=color.rgb(255, 90, 90), visible=False)

# ---------- Game state ----------
snake = []
direction = (1, 0)
pending = None
score = 0
step_interval = STEP_START
step_timer = 0.0
game_over = False
food_pos = (0, 0)
snake_entities = []

HEAD_COLOR = color.rgb(140, 255, 150)
BODY_A = color.rgb(55, 200, 95)
BODY_B = color.rgb(40, 170, 75)


def world_pos(gx, gy, y=0.5):
    return Vec3(gx - HALF + 0.5, y, gy - HALF + 0.5)


def make_entity():
    e = Entity(model='cube', scale=0.86, color=BODY_A)
    return e


def recolor():
    for i, e in enumerate(snake_entities):
        if i == 0:
            e.color = HEAD_COLOR
        else:
            e.color = BODY_A if i % 2 == 0 else BODY_B


def spawn_food():
    global food_pos
    snake_set = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake_set]
    food_pos = random.choice(free)
    food.position = Vec3(food_pos[0] - HALF + 0.5, 0.6, food_pos[1] - HALF + 0.5)


def reset():
    global snake, direction, pending, score, step_interval, step_timer
    global game_over, snake_entities, food_pos
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(9, 9), (8, 9), (7, 9)]
    direction = (1, 0)
    pending = None
    score = 0
    step_interval = STEP_START
    step_timer = 0.0
    game_over = False
    for _ in snake:
        e = make_entity()
        e.position = world_pos(*snake[snake_entities.__len__()] if False else (0, 0), 0.5)  # placeholder, replaced below
        snake_entities.append(e)
    # set initial positions properly
    for i, (gx, gy) in enumerate(snake):
        snake_entities[i].position = world_pos(gx, gy)
    recolor()
    spawn_food()
    score_text.text = 'Score: 0'
    gameover_text.visible = False


def move():
    global score, step_interval, game_over

    if pending is not None:
        if not (pending[0] == -direction[0] and pending[1] == -direction[1]):
            direction = pending
        pending = None

    nx, ny = snake[0][0] + direction[0], snake[0][1] + direction[1]
    eats = (nx, ny) == food_pos

    # cell availability: tail cell frees up if we are not growing
    occupied = set(snake) if eats else set(snake[:-1])

    if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in occupied:
        game_over = True
        gameover_text.visible = True
        return

    snake.insert(0, (nx, ny))

    if eats:
        score += 1
        step_interval = max(STEP_MIN, step_interval * SPEED_UP)
        score_text.text = f'Score: {score}'
        # grow: add a new segment at the tail
        new_e = make_entity()
        new_e.position = snake_entities[-1].position
        snake_entities.append(new_e)
        spawn_food()
    else:
        snake.pop()

    recolor()


def input(key):
    global pending
    if key == 'r':
        reset()
        return
    d = None
    if key in ('up', 'w'):
        d = (0, 1)
    elif key in ('down', 's'):
        d = (0, -1)
    elif key in ('left', 'a'):
        d = (-1, 0)
    elif key in ('right', 'd'):
        d = (1, 0)
    if d is not None:
        # prevent 180-degree reversal
        if not (d[0] == -direction[0] and d[1] == -direction[1]):
            pending = d


def update():
    global step_timer

    if not game_over:
        step_timer += time.dt
        if step_timer >= step_interval:
            step_timer = 0.0
            move()

    # smooth movement between grid cells
    t = min(1.0, time.dt * 14.0)
    for i, (gx, gy) in enumerate(snake):
        if i < len(snake_entities):
            target = world_pos(gx, gy)
            snake_entities[i].position = lerp(snake_entities[i].position, target, t)

    # food animation
    food.y = 0.6 + math.sin(time.time * 4.0) * 0.14
    food.rotation_y += time.dt * 2.5

    s = 1.0 + math.sin(time.time * 5.0) * 0.08
    food.scale = Vec3(0.65 * s, 0.65 * s, 0.65 * s)


reset()
app.run()
