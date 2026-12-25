from ursina import *
import random
import time

app = Ursina()

GRID = 20
TILE = 1.0

# ---- Camera: angled top-down view ----
camera = Camera()
render.camera = camera
camera.position = (0, 7, 7)
camera.look_at((0, 0, 0))

# ---- Lights ----
ambient = AmbientLight(color=color.white, intensity=0.6)
sun = DirectionalLight('sun', position=(15, 25, 15), color=color.white)
sun.shadow_cast = True
sun.shadow_distance = 25

# ---- Floor + grid lines ----
floor = Entity(color=color(0.16, 0.16, 0.17), scale=(GRID, 1, GRID), position=(0, -0.45, 0))
line_color = color(0.30, 0.30, 0.31)
for i in range(GRID + 1):
    cx = (i - GRID / 2) * TILE
    for j in range(GRID):
        cz = (j - GRID / 2) * TILE
        Box(color=line_color, scale=(0.02, 0.09, 0.02), position=(cx, -0.44, cz))
        Box(color=line_color, scale=(0.02, 0.09, 0.02), position=(cz, -0.44, cx))

# ---- UI ----
info = Text(text='Arrows / WASD: Move    •    R: Restart',
            origin=(0.5, 0.02), position=(-1.3, 0.12),
            scale=0.9, anchor='top-left', color=color.light_gray)

label = Text(text='Snake 3D', origin=(0.5, 0.98), position=(-1.3, 1.75),
             scale=1.3, anchor='top-left', color='white')


# ---- Game state ----
snake_cubes = []
snake_positions = []   # (x, z) grid coords, head first
direction = Vector3(1, 0, 0)
food_pos = (0, 0)
food_cube = None
score = 0
tick_interval = 0.2
state = 'running'
last_time = time.time()

SNAKE_COLORS = [
    color(0.35, 0.95, 0.35),
    color(0.25, 0.78, 0.25),
    color(0.15, 0.61, 0.15),
    color(0.08, 0.45, 0.08),
    color(0.02, 0.30, 0.02),
]


def new_game():
    global snake_cubes, snake_positions, direction, food_pos, food_cube, \
           score, tick_interval, state, last_time

    for c in snake_cubes:
        c.destroy()
    snake_cubes = []
    if food_cube:
        food_cube.destroy()
        food_cube = None

    snake_positions = [(0, 0), (-1, 0), (2, 0)]
    direction = Vector3(1, 0, 0)
    score = 0
    tick_interval = 0.2
    state = 'running'
    last_time = time.time()

    body_cubes = []
    for i, pos in enumerate(snake_positions):
        cube = Box(color=SNAKE_COLORS[i % len(SNAKE_COLORS)],
                   scale=(0.9, 0.9, 0.9),
                   position=(pos[0] * TILE, 0, pos[1] * TILE))
        body_cubes.append(cube)

    for cube, pos in zip(body_cubes, snake_positions):
        cube.position = (pos[0] * TILE, 0, pos[1] * TILE)
    snake_cubes = body_cubes

    food_pos = random_free_cell()
    food_cube = Box(color=color(0.95, 0.2, 0.2),
                    scale=(0.9, 0.9, 0.9),
                    position=(food_pos[0] * TILE, 0, pos=None))


def random_free_cell():
    while True:
        cell = (random.randint(0, GRID - 1), random.randint(0, GRID - 1))
        if cell not in snake_positions:
            return cell


def update_score():
    label.text = f'Snake 3D\nScore: {score}\nLength: {len(snake_positions)}'


def make_cube(pos):
    cube = Box(color=SNAKE_COLORS[0],
               scale=(0.9, 0.9, 0.9),
               position=(pos[0] * TILE, 0, pos[1] * TILE))
    return cube


def sync_positions():
    for cube, pos in zip(snake_cubes, snake_positions):
        cube.position = (pos[0] * TILE, 0, pos[1] * TILE)


def control(key):
    d = direction.copy()
    if key in ('up', 'w'):
        d = Vector3(0, 0, -1)
    elif key in ('down', 's'):
        d = Vector3(0, 0, 1)
    elif key in ('left', 'a'):
        d = Vector3(-1, 0, 0)
    elif key in ('right', 'd'):
        d = Vector3(1, 0, 0)
    if d.x == -direction.x and d.z == -direction.z:
        return  # prevent reversing into itself
    direction = d


def game_over():
    global state
    state = 'over'
    for c in snake_cubes:
        c.color = color(0.8, 0.1, 0.1)
    label.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    label.position = (-1.3, 0.45)
    label.scale = 1.6


def tick():
    global score, tick_interval
    head_x, head_z = snake_positions[0]
    nx = head_x + int(round(direction.x))
    nz = head_z + int(round(direction.z))
    new_head = (nx, nz)

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return
    if new_head in snake_positions:
        game_over()
        return

    snake_positions.insert(0, new_head)
    if new_head == food_pos:
        score += 1
        tick_interval = max(0.05, tick_interval - 0.005)
        food_pos = random_free_cell()
        food_cube.position = (food_pos[0] * TILE, 0, 0)
        snake_cubes.insert(0, make_cube(new_head))
    else:
        snake_positions.pop()
        snake_cubes.pop()

    sync_positions()
    update_score()


def game_loop():
    global last_time, state
    if state == 'running':
        now = time.time()
        if now - last_time >= tick_interval:
            last_time = now
            tick()
    else:
        update_score()
    check_input()
    app.update()


def check_input():
    if 'r' in mouse.keys or 'backspace' in mouse.keys or 'return' in mouse.keys:
        new_game()
        return
    if state != 'running':
        return
    control('up')


def input(action, key):
    if action == 'up':
        if key in ('r', 'backspace', 'return'):
            new_game()
            return
        if state == 'running':
            control(key)
    elif action == 'down':
        if key in ('r', 'backspace', 'return'):
            new_game()


new_game()

schedule.fixed_ticks(120, game_loop)

app.run()
