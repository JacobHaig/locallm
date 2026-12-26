from ursina import *
import random

# ------------------------------------------------------------------ config
GRID          = 20          # 20 x 20 board
START_SPEED   = 4.0         # cells per second
SPEED_PER_APPLE = 0.28      # speed gain per eaten cube
MAX_SPEED     = 11.0        # cap

C_FLOOR = color.rgb(38, 52, 64)
C_GRID  = color.rgb(72, 94, 110)
C_WALL  = color.rgb(205, 215, 230)
C_HEAD  = color.rgb(190, 255, 120)
C_BODY  = color.rgb(60, 200, 110)
C_DEAD  = color.rgb(255, 90, 70)
C_FOOD  = color.rgb(255, 80, 80)

# ------------------------------------------------------------------ window / camera
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(14, 16, 24)
window.exit_on_esc = False
scene.background.color = color.rgb(14, 16, 24)

camera.position = (0, 22, -22)
camera.rotation = (45, 0, 0)          # looking down at the board at an angle
camera.fov = 60

AmbientLight(color=color.rgba(0.50, 0.50, 0.60, 0.85))
DirectionalLight(rotation=(55, -30, 0), color=color.rgba(1.0, 0.97, 0.90, 0.70))

# ------------------------------------------------------------------ board
def cell_to_world(cx, cz):
    """grid cell (0..GRID-1) -> world position of its centre"""
    return Vec3(cx - (GRID - 1) / 2, 0.5, cz - (GRID - 1) / 2)

Entity(model='cube', scale=(GRID, 1, GRID), position=(0, -0.5, 0), color=C_FLOOR)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.05, 0.04, GRID), position=(p, 0.02, 0), color=C_GRID)
    Entity(model='cube', scale=(GRID, 0.04, 0.05), position=(0, 0.02, p), color=C_GRID)

Entity(model='cube', scale=(GRID + 0.4, 1, 0.2), position=(0, 0.5, -(GRID / 2 + 0.1)), color=C_WALL)
Entity(model='cube', scale=(GRID + 0.4, 1, 0.2), position=(0, 0.5,  (GRID / 2 + 0.1)), color=C_WALL)
Entity(model='cube', scale=(0.2, 1, GRID + 0.4), position=(-(GRID / 2 + 0.1), 0.5, 0), color=C_WALL)
Entity(model='cube', scale=(0.2, 1, GRID + 0.4), position=( (GRID / 2 + 0.1), 0.5, 0), color=C_WALL)

# ------------------------------------------------------------------ entities
food = Entity(model='cube', scale=0.8, color=C_FOOD, rotation=(0, 0, 0))

snake_cells = []      # list of (x, z) grid coords, head first
segments    = []      # list of cube entities, head first

score       = 0
game_over   = False
paused      = False
move_timer  = 0.0
current_dir = (0, 1)          # +z == "up" on screen
pending_dirs = []
food_cell   = None
ALL_CELLS   = [(x, z) for x in range(GRID) for z in range(GRID)]

# ------------------------------------------------------------------ UI
score_text = Text(text='', position=(-0.90, 0.44), scale=1.8, color=color.green, parent=camera.ui)
speed_text = Text(text='', position=(-0.90, 0.36), scale=1.3, color=color.light_gray, parent=camera.ui)
hint_text  = Text(text='Arrows / WASD to steer   |   P pause   |   R restart   |   ESC quit',
                  position=(0, -0.46), origin=(0, 0), scale=1.1, color=color.gray, parent=camera.ui)
over_text  = Text(text='', position=(0, 0.10), origin=(0, 0), scale=4.0, color=color.orange,
                  parent=camera.ui, enabled=False)
sub_text   = Text(text='', position=(0, -0.02), origin=(0, 0), scale=2.0, color=color.white,
                  parent=camera.ui, enabled=False)

# ------------------------------------------------------------------ game logic
def current_speed():
    return min(MAX_SPEED, START_SPEED + score * SPEED_PER_APPLE)


def update_hud():
    score_text.text = f'SCORE  {score}'
    speed_text.text = f'SPEED  {current_speed():.1f}'


def add_segment(cell, head=False):
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
               position=cell_to_world(*cell), color=C_HEAD if head else C_BODY)
    segments.append(e)
    return e


def spawn_food():
    global food_cell
    free = [c for c in ALL_CELLS if c not in snake_cells]
    if not free:                                   # board completely filled -> win
        crash('YOU WIN!', 'The board is full. Amazing!')
        return
    food_cell = random.choice(free)
    food.position = cell_to_world(*food_cell)
    food.enabled = True


def crash(message, sub=''):
    global game_over
    game_over = True
    food.enabled = False
    over_text.text = message
    over_text.enabled = True
    sub_text.text = sub if sub else 'Press  R  to restart'
    sub_text.enabled = True
    for s in segments:
        s.color = C_DEAD
    try:
        camera.shake(duration=0.35, strength=3)
    except Exception:
        pass


def step():
    global game_over, score, food_cell

    # take the next valid steering direction
    while pending_dirs:
        d = pending_dirs.pop(0)
        if len(snake_cells) > 1 and d == (-current_dir[0], -current_dir[1]):
            continue                              # ignore 180 degree turns
        current_dir = d
        break

    hx, hz = snake_cells[0]
    nx, nz = hx + current_dir[0], hz + current_dir[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        crash('CRASHED INTO THE WALL!')
        return

    eating = ((nx, nz) == food_cell)

    # self collision (tail cell is freed unless we just grew)
    body = snake_cells if eating else snake_cells[:-1]
    if (nx, nz) in body:
        crash('YOU BIT YOURSELF!')
        return

    snake_cells.insert(0, (nx, nz))
    if segments:
        segments[0].color = C_BODY
    add_segment((nx, nz), head=True)

    if eating:
        score += 1
        spawn_food()
    else:
        snake_cells.pop()
        destroy(segments.pop())

    update_hud()


def reset():
    global score, game_over, paused, move_timer, current_dir, food_cell
    for s in segments:
        destroy(s)
    segments.clear()
    snake_cells.clear()
    pending_dirs.clear()

    score, game_over, paused, move_timer = 0, False, False, 0.0
    current_dir = (0, 1)

    for c in [(10, 10), (10, 9), (10, 8)]:
        snake_cells.append(c)
    add_segment(snake_cells[0], head=True)
    add_segment(snake_cells[1])
    add_segment(snake_cells[2])

    over_text.enabled = False
    sub_text.enabled = False
    spawn_food()
    update_hud()


# ------------------------------------------------------------------ input
KEYMAP = {
    'up arrow': (0, 1), 'up': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 'down': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'left': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'right': (1, 0), 'd': (1, 0),
}


def input(key):
    global paused
    if key == 'r':
        reset()
        return
    if key == 'escape':
        application.quit()
        return
    if key == 'p':
        if not game_over:
            paused = not paused
            hint_text.text = 'PAUSED  -  press P to resume' if paused else \
                             'Arrows / WASD to steer   |   P pause   |   R restart   |   ESC quit'
        return
    if key in KEYMAP and not game_over and not paused and len(pending_dirs) < 3:
        pending_dirs.append(KEYMAP[key])


# ------------------------------------------------------------------ main loop
def update():
    # food animation
    if food_cell is not None and food.enabled:
        food.rotation_y += time.dt * 120
        pulse = 0.75 + 0.20 * (0.5 + 0.5 * sin(time.time() * 6))
        food.scale = (pulse, pulse, pulse)
        food.y = 0.5 + 0.12 * abs(sin(time.time() * 3))

    if game_over or paused:
        return

    move_timer += time.dt
    interval = 1.0 / current_speed()
    guard = 0
    while move_timer >= interval and not game_over and guard < 5:
        move_timer -= interval
        guard += 1
        step()


# ------------------------------------------------------------------ go
reset()
app.run()
