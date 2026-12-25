from ursina import *
import random
import math

GRID = 20
HALF = GRID / 2.0
BASE_STEP = 0.16
MIN_STEP = 0.05

app = Ursina()

scene.background_color = color.rgb(12, 15, 22)

camera.position = (0, 24, -15)
camera.look_at(Vec3(0, 0, 0.5))
camera.fov = 60

AmbientLight(color=color.white * 0.55)
DirectionalLight(rotation=(45, -30, 0))

# Board
board = Entity(model='plane', scale=(GRID + 1, 1, GRID + 1), color=color.rgb(20, 26, 38))
for i in range(GRID + 1):
    p = i - HALF
    Line(p1=(p, 0.01, -HALF), p2=(p, 0.01, HALF), color=color.rgb(45, 55, 75))
    Line(p1=(-HALF, 0.01, p), p2=(HALF, 0.01, p), color=color.rgb(45, 55, 75))

score_text = Text(text='Score: 0', position=(-0.82, 0.42), scale=2.2,
                  color=color.white, origin=(0, 0))
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=5, color=color.rgb(255, 90, 90))

food = Entity(model='cube', color=color.rgb(255, 70, 90), scale=(0.85, 0.85, 0.85))

snake = []
snake_entities = []
direction = (1, 0)
pending = None
score = 0
step_time = BASE_STEP
elapsed = 0.0
game_over = False
food_pos = (0, 0)


def spawn_food():
    global food_pos, game_over
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        return
    food_pos = random.choice(free)
    food.position = (food_pos[0] - 9.5, 0.5, food_pos[1] - 9.5)


def sync_snake_entities():
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, e in enumerate(snake_entities):
        gx, gz = snake[i]
        e.position = (gx - 9.5, 0.5, gz - 9.5)
        e.color = color.rgb(90, 255, 120) if i == 0 else color.rgb(40, 170, 80)


def reset():
    global snake, direction, pending, score, step_time, elapsed, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending = None
    score = 0
    step_time = BASE_STEP
    elapsed = 0.0
    game_over = False
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    sync_snake_entities()
    spawn_food()


def step():
    global direction, pending, score, step_time, game_over
    if pending is not None and pending != (-direction[0], -direction[1]):
        direction = pending
    pending = None

    head_x, head_z = snake[0]
    nx = head_x + direction[0]
    nz = head_z + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in snake:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    snake.insert(0, (nx, nz))
    if (nx, nz) == food_pos:
        score += 1
        score_text.text = 'Score: ' + str(score)
        step_time = max(MIN_STEP, BASE_STEP - score * 0.007)
        spawn_food()
    else:
        snake.pop()
    sync_snake_entities()


def update():
    global elapsed
    if not game_over:
        elapsed += time.dt
        if elapsed >= step_time:
            elapsed = 0.0
            step()
    food.rotation_y += time.dt * 4
    food.y = 0.5 + math.sin(time.time * 4) * 0.12


def input(key):
    global pending
    if key in ('left', 'a'):
        pending = (-1, 0)
    elif key in ('right', 'd'):
        pending = (1, 0)
    elif key in ('up', 'w'):
        pending = (0, 1)
    elif key in ('down', 's'):
        pending = (0, -1)
    elif key == 'r':
        reset()


reset()
app.run()
