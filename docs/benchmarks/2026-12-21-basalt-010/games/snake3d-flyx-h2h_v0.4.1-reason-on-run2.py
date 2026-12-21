from ursina import *
import random
from collections import deque

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

editor_camera = Entity(enabled=False)
camera.position = (0, 24, 20)
camera.rotation = (50, 0, 0)

# ---------- helpers ----------
def cell_to_world(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

# ---------- board ----------
board = Entity(model='plane', scale=(GRID, 1, GRID), y=0,
               color=color.rgb(35, 70, 35), texture='white_cube',
               texture_scale=(GRID, GRID), collider=None)

wall_color = color.rgb(80, 80, 110)
def make_wall(pos, scl):
    Entity(model='cube', position=pos, scale=scl, color=wall_color, collider=None)

make_wall((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1))
make_wall((0, 0.5,  GRID / 2 + 0.5), (GRID + 2, 1, 1))
make_wall((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID + 2))
make_wall(( GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID + 2))

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\n\nPress R to restart',
                      position=(0, 0), origin=(0, 0), scale=2.5,
                      color=color.red, enabled=False)

# ---------- game state ----------
snake = deque()
segments = []          # entities, segments[0] is the head
direction = (1, 0)
dir_queue = deque()
food_cell = None
food = None
score = 0
alive = True
timer = 0.0

def spawn_food():
    global food_cell, food
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if not free:
        return
    food_cell = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, color=color.red,
                  position=cell_to_world(food_cell) + Vec3(0, 0.15, 0))

def reset_game():
    global direction, score, alive, timer, food, food_cell
    for ent in segments:
        destroy(ent)
    segments.clear()
    snake.clear()
    dir_queue.clear()
    if food:
        destroy(food)
        food = None
    food_cell = None

    direction = (1, 0)
    score = 0
    alive = True
    timer = 0.0
    game_over_text.enabled = False

    start = [(10, 10), (9, 10), (8, 10)]
    for cell in start:
        ent = Entity(model='cube', scale=0.9, color=color.lime,
                     position=cell_to_world(cell), collider=None)
        segments.append(ent)
        snake.append(cell)
    segments[0].color = color.yellow
    segments[0].scale = 1.0

    spawn_food()
    score_text.text = 'Score: 0'

def die():
    global alive
    alive = False
    game_over_text.enabled = True

def step():
    global direction, score, food

    while dir_queue:
        d = dir_queue.popleft()
        if (d[0] != -direction[0] or d[1] != -direction[1]) and d != direction:
            direction = d
            break

    head = snake[0]
    nxt = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if not (0 <= nxt[0] < GRID and 0 <= nxt[1] < GRID):
        die()
        return

    eating = (nxt == food_cell)

    # self collision (tail cell is safe when not growing)
    if eating:
        body = set(list(snake)[1:])
    else:
        body = set(list(snake)[1:-1]) if len(snake) > 2 else set()
    if nxt in body:
        die()
        return

    old_head_cell = head
    segments[0].position = cell_to_world(nxt)
    snake.appendleft(nxt)

    if eating:
        score += 1
        new_ent = Entity(model='cube', scale=0.9, color=color.lime,
                         position=cell_to_world(old_head_cell), collider=None)
        segments.insert(1, new_ent)
        spawn_food()
    else:
        dead_ent = segments.pop()
        destroy(dead_ent)
        snake.pop()

def update():
    global timer
    if not alive:
        return
    if food:
        food.rotation_y += time.dt * 120
        food.rotation_x += time.dt * 60
    interval = max(0.07, 0.2 - score * 0.004)
    timer += time.dt
    while timer >= interval:
        timer -= interval
        step()
        if not alive:
            break
    score_text.text = f'Score: {score}'

def input(key):
    dirs = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs and alive:
        if len(dir_queue) < 3:
            dir_queue.append(dirs[key])
    if key == 'r':
        reset_game()

reset_game()
app.run()
