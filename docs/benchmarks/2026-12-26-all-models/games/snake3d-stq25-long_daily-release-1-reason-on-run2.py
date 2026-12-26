from ursina import *
import random

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
if hasattr(app, 'editor_camera'):
    app.editor_camera.enabled = False

GRID = 20
OFFSET = (GRID - 1) / 2

def cell_pos(x, y):
    return Vec3(x - OFFSET, 0, y - OFFSET)

# --- board ---
floor = Entity(model='plane', scale=(GRID, GRID), position=(0, -0.5, 0), color=color.dark_gray)
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, -0.49, 0), color=color.gray)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, -0.49, p), color=color.gray)

WH = 0.6
Entity(model='cube', scale=(GRID + 0.4, WH, 0.2), position=(0, WH / 2 - 0.5, -GRID / 2 - 0.1), color=color.gray)
Entity(model='cube', scale=(GRID + 0.4, WH, 0.2), position=(0, WH / 2 - 0.5, GRID / 2 + 0.1), color=color.gray)
Entity(model='cube', scale=(0.2, WH, GRID + 0.4), position=(-GRID / 2 - 0.1, WH / 2 - 0.5, 0), color=color.gray)
Entity(model='cube', scale=(0.2, WH, GRID + 0.4), position=(GRID / 2 + 0.1, WH / 2 - 0.5, 0), color=color.gray)

camera.position = (0, 26, 15)
camera.rotation_x = 62

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)

# --- state ---
snake = []
segments = []
direction = None
pending = None
food = None
score = 0
alive = True
timer = 0.0
game_over_text = None

DIRS = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}

def make_segment(pos):
    return Entity(model='cube', scale=0.9, position=cell_pos(pos[0], pos[1]), color=color.green)

def spawn_food():
    global food
    if food:
        food.destroy()
        food = None
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        game_over()
        return
    cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=color.red, position=cell_pos(*cell))
    food.rotation_y = 45
    food.cell = cell

def reset():
    global snake, segments, direction, pending, score, alive, timer, food, game_over_text
    for s in segments:
        s.destroy()
    if food:
        food.destroy()
    if game_over_text:
        game_over_text.destroy()
    snake = [(GRID // 2 + 1, GRID // 2), (GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2)]
    segments = [make_segment(p) for p in snake]
    segments[0].color = color.lime
    direction = DIRS['right']
    pending = direction
    score = 0
    alive = True
    timer = 0.0
    food = None
    game_over_text = None
    spawn_food()
    score_text.text = 'Score: 0'

def game_over():
    global alive, game_over_text
    alive = False
    game_over_text = Text(text='GAME OVER - press R to restart',
                          origin=(0, 0), position=(0, 0), scale=2.2, color=color.red, parent=camera.ui)

def set_direction(name):
    global pending
    d = DIRS[name]
    if (d[0] + direction[0], d[1] + direction[1]) == (0, 0):
        return  # no reversing into yourself
    pending = d

def input(key):
    if key in ('up arrow', 'w'):
        set_direction('up')
    elif key in ('down arrow', 's'):
        set_direction('down')
    elif key in ('left arrow', 'a'):
        set_direction('left')
    elif key in ('right arrow', 'd'):
        set_direction('right')
    elif key == 'r':
        reset()

def update():
    global timer
    if food:
        food.rotation_y += time.dt * 90
    if not alive:
        return
    interval = max(0.06, 0.22 - score * 0.006)
    timer += time.dt
    if timer >= interval:
        timer = 0.0
        step()

def step():
    global direction, snake, segments, score
    direction = pending
    dx, dz = direction
    head = snake[0]
    new = (head[0] + dx, head[1] + dz)
    if new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID:
        game_over()
        return
    ate = food is not None and new == food.cell
    body = snake if ate else snake[:-1]
    if new in body:
        game_over()
        return
    snake.insert(0, new)
    segments.insert(0, make_segment(new))
    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        segments[0].color = color.lime
        spawn_food()
    else:
        snake.pop()
        segments.pop().destroy()
    for i, seg in enumerate(segments):
        seg.position = cell_pos(*snake[i])

reset()
app.run()
