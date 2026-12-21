from ursina import *
from math import sin
import random

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False

# --- Camera looking down at an angle ---
camera.position = (0, 22, 19)
camera.rotation_x = -52
camera.fov = 60

# --- Board ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_tile',
               color=color.dark_gray, collider=None)

wall_color = color.rgb(90, 90, 110)
Entity(model='cube', color=wall_color, scale=(GRID + 2, 1, 1),
       position=(0, 0.5, -GRID / 2 - 0.5), collider=None)
Entity(model='cube', color=wall_color, scale=(GRID + 2, 1, 1),
       position=(0, 0.5, GRID / 2 + 0.5), collider=None)
Entity(model='cube', color=wall_color, scale=(1, 1, GRID),
       position=(-GRID / 2 - 0.5, 0.5, 0), collider=None)
Entity(model='cube', color=wall_color, scale=(1, 1, GRID),
       position=(GRID / 2 + 0.5, 0.5, 0), collider=None)

# --- Food ---
food = Entity(model='cube', color=color.yellow, scale=0.8, collider=None)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, parent=camera.ui)
hint_text = Text(text='Arrows / WASD to steer  -  R to restart',
                 position=(-0.85, -0.45), scale=1.4,
                 color=color.gray, parent=camera.ui)
gameover_text = Text(text='', origin=(0, 0), position=(0, 0), scale=3,
                     color=color.red, parent=camera.ui)

# --- Game state ---
snake_cells = []
snake_entities = []
direction = Vec2(1, 0)
pending = Vec2(1, 0)
food_cell = None
score = 0
alive = False
timer = 0.0
interval = START_INTERVAL


def world_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


def spawn_food():
    global food_cell
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in snake_cells]
    if not free:
        gameover_text.text = 'You win!\nPress R to restart'
        return False
    food_cell = random.choice(free)
    food.position = world_pos(food_cell)
    food.enabled = True
    return True


def reset_game():
    global direction, pending, score, interval, timer, alive, food_cell
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake_cells.clear()

    mid = GRID // 2
    start = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]  # head first, moving +x
    for i, c in enumerate(start):
        e = Entity(model='cube', scale=0.9, collider=None,
                   color=color.lime if i == 0 else color.green,
                   position=world_pos(c))
        snake_cells.append(c)
        snake_entities.append(e)

    direction = Vec2(1, 0)
    pending = Vec2(1, 0)
    score = 0
    interval = START_INTERVAL
    timer = 0.0
    alive = True
    gameover_text.text = ''
    score_text.text = 'Score: 0'
    spawn_food()


def game_over():
    global alive
    alive = False
    gameover_text.text = 'Game Over!\nScore: {0}\nPress R to restart'.format(score)


def step():
    global direction, pending, score, interval

    direction = pending
    hx, hy = snake_cells[0]
    nx, ny = hx + direction.x, hy + direction.y

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        game_over()
        return

    growing = ((nx, ny) == food_cell)

    # self collision (tail moves away unless growing)
    body = snake_cells if growing else snake_cells[:-1]
    if (nx, ny) in body:
        game_over()
        return

    snake_cells.insert(0, (nx, ny))

    if growing:
        e = Entity(model='cube', scale=0.9, collider=None,
                   color=color.green, position=world_pos(snake_cells[-1]))
        snake_entities.append(e)
        score += 1
        interval = max(MIN_INTERVAL, interval * 0.94)
        score_text.text = 'Score: {0}'.format(score)
        if not spawn_food():
            return

    # move tail entity to become the new head
    e = snake_entities.pop()
    e.position = world_pos((nx, ny))
    snake_entities.insert(0, e)

    # head highlight
    for i, seg in enumerate(snake_entities):
        seg.color = color.lime if i == 0 else color.green


def update():
    global timer
    if not alive:
        return
    timer += time.dt
    if timer >= interval:
        timer = 0.0
        step()
    if food.enabled:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + sin(time.time() * 3) * 0.12


def input(key):
    keymap = {
        'up arrow':   Vec2(0, 1),  'w': Vec2(0, 1),
        'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
        'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
        'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
    }
    if key in keymap:
        nd = keymap[key]
        if nd != direction * -1:  # no 180-degree turns
            pending = nd
    if key == 'r':
        reset_game()


reset_game()
app.run()
