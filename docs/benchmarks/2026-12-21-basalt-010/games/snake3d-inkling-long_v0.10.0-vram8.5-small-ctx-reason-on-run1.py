from ursina import *
from math import sin
from random import choice

GRID = 20
HALF = (GRID - 1) / 2

app = Ursina(title='Snake')

camera.position = (0, 26, -22)
camera.fov = 60
try:
    camera.look_at(0, 0, 0)
except Exception:
    camera.rotation = (-130, 0, 0)

AmbientLight()
DirectionalLight(direction=(0, -1, -0.3))

board = Entity(model='cube', scale=(GRID, 0.5, GRID), color=color.dark_green, position=(0, -0.25, 0))
for i in range(GRID + 1):
    t = i - GRID / 2
    Line(start=(t, 0.02, -GRID / 2), end=(t, 0.02, GRID / 2), color=color.dark_gray)
    Line(start=(-GRID / 2, 0.02, t), end=(GRID / 2, 0.02, t), color=color.dark_gray)

score_text = Text(text='Score: 0', position=(-0.6, 0.88), scale=2, color=color.white)
info_text = Text(text='Arrows / WASD to steer   |   R to restart', position=(0, -0.92), scale=1.3, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=3.5, color=color.red)
game_over_text.visible = False

food = Entity(model='cube', scale=0.7, color=color.orange, position=(0, 0.45, 0))

snake = []
snake_entities = []
direction = (1, 0)
pending_dir = (1, 0)
food_pos = (0, 0)
score = 0
step_time = 0.18
timer = 0
game_over = False


def cell_pos(cx, cz):
    return Vec3(cx - HALF, 0.45, cz - HALF)


def sync_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', scale=0.9, color=color.green, position=(0, 0.45, 0)))
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for i, (cx, cz) in enumerate(snake):
        e = snake_entities[i]
        e.position = cell_pos(cx, cz)
        e.color = color.lime if i == 0 else color.green


def end_game(reason):
    global game_over
    game_over = True
    game_over_text.text = 'Game Over - ' + reason + ' - press R'
    game_over_text.visible = True


def spawn_food():
    global food_pos
    snake_set = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_set]
    if not free:
        end_game('Board full!')
        return
    food_pos = choice(free)
    food.position = cell_pos(*food_pos)


def reset():
    global snake, snake_entities, direction, pending_dir, score, step_time, timer, game_over
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_dir = direction
    score = 0
    step_time = 0.18
    timer = 0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    for cx, cz in snake:
        snake_entities.append(Entity(model='cube', scale=0.9, color=color.green, position=cell_pos(cx, cz)))
    sync_entities()
    spawn_food()


def step():
    global direction, score, step_time
    direction = pending_dir
    dx, dz = direction
    nx = snake[0][0] + dx
    nz = snake[0][1] + dz
    eating = (nx, nz) == food_pos
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game('Hit the wall')
        return
    body = set(snake) if eating else set(snake[:-1])
    if (nx, nz) in body:
        end_game('Hit yourself')
        return
    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = 'Score: ' + str(score)
        step_time = max(0.05, 0.18 - score * 0.006)
        spawn_food()
    else:
        snake.pop()
    sync_entities()


def input(key):
    k = key.lower()
    if k == 'r':
        reset()
        return
    if game_over:
        return
    new = None
    if k in ('up arrow', 'w'):
        new = (0, 1)
    elif k in ('down arrow', 's'):
        new = (0, -1)
    elif k in ('left arrow', 'a'):
        new = (-1, 0)
    elif k in ('right arrow', 'd'):
        new = (1, 0)
    if new is None:
        return
    if new == (-direction[0], -direction[1]) or new == (-pending_dir[0], -pending_dir[1]):
        return
    pending_dir = new


def update():
    if not game_over:
        timer += time.dt
        while timer >= step_time and not game_over:
            timer -= step_time
            step()
    food.rotation_y += time.dt * 2.5
    food.y = 0.45 + sin(time.time * 5) * 0.12


reset()
app.run()
