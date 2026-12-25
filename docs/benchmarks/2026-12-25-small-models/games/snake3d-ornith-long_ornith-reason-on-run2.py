from ursina import *
import random

app = Ursina()

GRID = 20
CELL = 1

app.title = "3D Snake"

# ---- Ground + grid ----
floor = Plane(color=color.dimgrey, scale=(GRID + 0.2, GRID + 0.2), position=(0, -0.02, 0))
for i in range(GRID + 1):
    c = i - 0.5
    col = color.white if (i == 0 or i == GRID) else color.midnight_blue
    Box(color=col, scale=(0.02, 0.02, GRID), position=(c, 0.01, 0))
    Box(color=col, scale=(GRID, 0.02, 0.02), position=(0, 0.01, c))

# ---- Walls (visual) around the board edges ----
for x in (-0.1, GRID + 0.1):
    for z in (-0.1, GRID + 0.1):
        Box(color=color.red, scale=(0.1, 0.4, GRID + 0.2), position=(x, 0.2, z))
        Box(color=color.red, scale=(GRID + 0.2, 0.4, 0.1), position=(x, 0.2, z))

# ---- Camera: fixed angled top-down view ----
camera.position = (0, 35, 0)
camera.rotation_x = -55
camera.look_at((0, -2, 0))
camera.control = 'fixed'

# ---- Game state ----
snake = []          # cube objects, head first
cells = []          # parallel list of (x, z) integer cells
food = None
food_pos = (0, 0)
direction = (0, -1)   # (dx, dz)
next_dir = (0, -1)
score = 0
speed = 0.12
acc = 0

def new_game():
    global snake, cells, food, direction, next_dir, score, speed, acc
    snake = []
    cells = []
    sx, sz = GRID // 2, GRID // 2
    for i in range(3):
        cube = Cube(color=color.lime, scale=(CELL, CELL, CELL),
                    position=(sx - i + 0.5, 0.5, sz + 0.5))
        snake.append(cube)
        cells.append((sx - i, sz))
    spawn_food()
    direction = (0, -1)
    next_dir = (0, -1)
    score = 0
    speed = 0.12
    acc = 0

def spawn_food():
    global food, food_pos
    for _ in range(GRID * GRID):
        x = random.randint(0, GRID - 1)
        z = random.randint(0, GRID - 1)
        if (x, z) not in cells:
            food = Cube(color=color.orange, scale=(CELL, CELL, CELL),
                        position=(x + 0.5, 0.5, z + 0.5))
            food_pos = (x, z)
            return
    end_game()  # board completely full

def set_dir(dx, dz):
    global direction, next_dir
    if (dx, dz) != (-direction[0], -direction[1]):   # no reversing into yourself
        next_dir = (dx, dz)

def move():
    global snake, cells, food, food_pos, score, speed, acc
    acc = 0
    if not snake:
        return
    direction = next_dir
    dx, dz = direction
    hx, hz = cells[0]
    nx, nz = hx + dx, hz + dz
    nc = (nx, nz)

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        return end_game()
    # self collision (tail moves away unless we are about to eat)
    check = cells[:-1] if (nc == food_pos or len(cells) == 1) else cells
    if nc in check:
        return end_game()

    # eat or advance
    if nc == food_pos:
        score += 1
        cells.insert(0, nc)
        food = None
        spawn_food()
    else:
        cells.pop()

    for i in range(len(cells)):
        x, z = cells[i]
        snake[i].position = (x + 0.5, 0.5, z + 0.5)

    if snake:
        snake[0].color = color.lime
    score_text.text = f'Score: {score}'

def end_game():
    global acc
    acc = 0
    over.visible = True

def input(action):
    if action in ('up arrow', 'w'):
        set_dir(0, 1)
    elif action in ('down arrow', 's'):
        set_dir(0, -1)
    elif action in ('left arrow', 'a'):
        set_dir(-1, 0)
    elif action in ('right arrow', 'd'):
        set_dir(1, 0)
    elif action == 'r':
        new_game()

# ---- Start game ----
new_game()

over = Text('GAME OVER', origin=(0.5, 1), position=(0, 16, -12), scale=3, color=color.red, visible=False)
score_text = Text('Score: 0', origin=(0.5, 1), position=(0, 13.5, -12), scale=1.6, color=color.white)
Text('Arrow keys / WASD to steer · R to restart', origin=(0.5, 0),
     position=(0, -5, -18), scale=1.2, color=color.lime)

# ---- Game loop (framerate independent) ----
def update(time, delta_time):
    global acc
    acc += delta_time
    if acc >= speed:
        acc = 0
        move()

app.run()
