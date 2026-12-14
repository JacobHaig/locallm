from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.size = (1000, 750)

# Board
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.6, color=color.rgb(30, 90, 30))
for i in range(GRID + 1):
    off = i - GRID / 2
    Entity(model='cube', scale=(GRID + 1, 0.05, 0.05), y=-0.48, z=off, color=color.rgba(255, 255, 255, 80))
    Entity(model='cube', scale=(0.05, 0.05, GRID + 1), y=-0.48, x=off, color=color.rgba(255, 255, 255, 80))

# Walls
wall_color = color.rgb(120, 80, 50)
h = 0.8
Entity(model='cube', scale=(GRID + 2, h, 1), y=h / 2 - 0.5, z= GRID / 2 + 0.5, color=wall_color)
Entity(model='cube', scale=(GRID + 2, h, 1), y=h / 2 - 0.5, z=-GRID / 2 - 0.5, color=wall_color)
Entity(model='cube', scale=(1, h, GRID + 2), y=h / 2 - 0.5, x= GRID / 2 + 0.5, color=wall_color)
Entity(model='cube', scale=(1, h, GRID + 2), y=h / 2 - 0.5, x=-GRID / 2 - 0.5, color=wall_color)

# Camera looking down at an angle
camera.position = (0, 24, -18)
camera.rotation = (53, 0, 0)

# UI
score_text = Text(text='', position=(-0.87, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), anchor='center', scale=2.5, color=color.red)

# Game objects
food_entity = Entity(model='cube', scale=0.8, color=color.gold)

snake = []
direction = []
pending = []
food_pos = None
game_over = False
score = 0
step_interval = 0.25
timer = 0.0
seg_entities = []

def cell_to_world(p):
    return Vec3(p[0] - GRID / 2 + 0.5, 0, p[1] - GRID / 2 + 0.5)

def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        food_pos = None
        food_entity.enabled = False
        return
    food_pos = random.choice(free)
    food_entity.enabled = True
    food_entity.position = cell_to_world(food_pos)

def rebuild_segments():
    while len(seg_entities) < len(snake):
        i = len(seg_entities)
        e = Entity(model='cube', scale=0.9, color=color.lime if i == 0 else color.green)
        seg_entities.append(e)
    for e in seg_entities[len(snake):]:
        destroy(e)
    del seg_entities[len(snake):]
    for i, e in enumerate(seg_entities):
        e.position = cell_to_world(snake[i])
        e.color = color.lime if i == 0 else color.green

def reset():
    global snake, direction, pending, game_over, score, step_interval, timer
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = [1, 0]
    pending = None
    game_over = False
    score = 0
    step_interval = 0.25
    timer = 0.0
    msg_text.text = ''
    rebuild_segments()
    spawn_food()

def step():
    global direction, pending, game_over, score, step_interval
    if pending is not None:
        direction = pending
        pending = None
    head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    if not (0 <= head[0] < GRID and 0 <= head[1] < GRID) or head in snake:
        game_over = True
        msg_text.text = 'GAME OVER - press R to restart'
        return

    snake.insert(0, head)
    if head == food_pos:
        score += 1
        step_interval = max(0.07, step_interval * 0.96)
        spawn_food()
    else:
        snake.pop()

    rebuild_segments()

def input(key):
    global direction, pending, game_over
    if key == 'r':
        reset()
        return
    if game_over:
        return
    dirs = {
        'w': [0, 1], 'up': [0, 1],
        's': [0, -1], 'down': [0, -1],
        'a': [-1, 0], 'left': [-1, 0],
        'd': [1, 0], 'right': [1, 0],
    }
    if key in dirs:
        new = dirs[key]
        if (new[0] + direction[0], new[1] + direction[1]) != (0, 0):
            pending = new

def update():
    global timer
    food_entity.rotation_y += time.dt * 90
    food_entity.y = 0.1 + abs(sin(time.time() * 4)) * 0.2
    score_text.text = f'Score: {score}'
    if game_over:
        return
    timer += time.dt
    if timer >= step_interval:
        timer -= step_interval
        step()

reset()
app.run()
