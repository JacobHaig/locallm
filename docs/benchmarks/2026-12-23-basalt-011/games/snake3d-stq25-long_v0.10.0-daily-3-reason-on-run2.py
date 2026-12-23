from ursina import *
import random

# ----------------------------- configuration ------------------------------
GRID        = 20          # 20 x 20 board
CELL        = 1.0         # size of one cell in world units
OFF         = (GRID - 1) / 2.0
HALF        = GRID * CELL / 2.0
START_SPEED = 0.16        # seconds per step
MIN_SPEED   = 0.055
SPEED_STEP  = 0.0045      # how much faster the game gets per food eaten

# ----------------------------- ursina setup -------------------------------
app = Ursina()
window.title = '3D Snake  (Ursina)'
window.exit_button.visible = False
window.fps_counter.enabled = False
Scene.background_color = color.rgb(16, 20, 30)

camera.position = (0, 18, -15)
camera.rotation = (50, 0, 0)
camera.fov = 90

DirectionalLight(direction=Vec3(-0.35, -1, 0.45))
AmbientLight(color=color.rgb(80, 90, 110), intensity=1)

# ----------------------------- static board -------------------------------
Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
       position=(0, -0.02, 0), color=color.rgb(38, 70, 46))

# grid lines
LINE = color.rgb(70, 110, 78)
for i in range(GRID + 1):
    Entity(model='cube', scale=(GRID * CELL, 0.02, 0.045),
           position=(0, 0.01, -HALF + i * CELL), color=LINE)
    Entity(model='cube', scale=(0.045, 0.02, GRID * CELL),
           position=(-HALF + i * CELL, 0.01, 0), color=LINE)

# walls
WALL_COLOR = color.rgb(120, 130, 150)
Entity(model='cube', scale=(GRID * CELL + 1.2, 1.0, 0.6),
       position=(0, 0.5, HALF + 0.3), color=WALL_COLOR)
Entity(model='cube', scale=(GRID * CELL + 1.2, 1.0, 0.6),
       position=(0, 0.5, -HALF - 0.3), color=WALL_COLOR)
Entity(model='cube', scale=(0.6, 1.0, GRID * CELL + 1.2),
       position=(HALF + 0.3, 0.5, 0), color=WALL_COLOR)
Entity(model='cube', scale=(0.6, 1.0, GRID * CELL + 1.2),
       position=(-HALF - 0.3, 0.5, 0), color=WALL_COLOR)

# ----------------------------- user interface -----------------------------
score_text = Text(text='', position=(-0.87, 0.45), scale=1.5, color=color.white)
hint_text  = Text(text='Arrows / WASD to steer      R to restart',
                  position=(-0.47, -0.46), scale=1.0, color=color.gray)
over_text  = Text(text='', position=(0, 0), scale=2.4,
                  color=color.rgb(255, 170, 60), center=True)

# ----------------------------- game state ---------------------------------
def cell_pos(cx, cz, y=0.5):
    return Vec3((cx - OFF) * CELL, y, (cz - OFF) * CELL)

snake_body  = []      # Entity list, head first
snake_cells = []      # grid coordinates, head first
direction   = (0, 1)  # committed direction (x, z)
dir_queue   = []      # buffered turns
food        = None
food_cell   = None
score       = 0
interval    = START_SPEED
timer       = 0.0
alive       = True


def make_segment(cell, index, length):
    """create the visual body part for snake_cells[index]"""
    if index == 0:                                   # head
        e = Entity(model='cube', scale=CELL * 1.0, position=cell_pos(*cell),
                   color=color.rgb(150, 240, 140))
        for side in (-1, 1):                        # eyes
            Entity(parent=e, model='cube', scale=0.18,
                   position=(side * 0.24, 0.26, 0.36), color=color.black)
    else:
        t = index / max(length, 1)
        c = color.rgb(int(90 - 35 * t), int(200 - 70 * t), int(90 - 35 * t))
        e = Entity(model='cube', scale=CELL * 0.92, position=cell_pos(*cell), color=c)
    return e


def spawn_food():
    global food, food_cell
    if food is not None:
        food.destroy()
        food = None
    taken = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in taken]
    if not free:
        alive = False
        over_text.text = 'YOU WIN!\nScore: %d\n\nPress R to restart' % score
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=CELL * 0.8,
                  position=cell_pos(*food_cell, y=0.55),
                  color=color.rgb(255, 195, 45))


def update_hud():
    score_text.text = 'Score: %d     Speed: %.1f' % (score, START_SPEED / interval)


def reset():
    global snake_body, snake_cells, direction, dir_queue
    global score, interval, timer, alive, food, food_cell

    for e in snake_body:
        e.destroy()
    snake_body = []
    if food is not None:
        food.destroy()
        food = None

    direction  = (0, 1)
    dir_queue  = []
    start      = GRID // 2
    snake_cells = [(start, start), (start, start - 1), (start, start - 2)]
    for i, c in enumerate(snake_cells):
        snake_body.append(make_segment(c, i, len(snake_cells)))

    score    = 0
    interval = START_SPEED
    timer    = 0.0
    alive    = True
    over_text.text = ''
    spawn_food()
    update_hud()


def queue_direction(d):
    last = dir_queue[-1] if dir_queue else direction
    if d == last or (d[0] == -last[0] and d[1] == -last[1]):
        return
    if len(dir_queue) < 2:
        dir_queue.append(d)


def game_over(msg):
    global alive
    alive = False
    for e in snake_body:
        e.color = color.rgb(210, 70, 70)
    over_text.text = '%s\nScore: %d\n\nPress R to restart' % (msg, score)


def step():
    global direction, food_cell, score, interval, food

    if dir_queue:
        direction = dir_queue.pop(0)

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over('You hit a wall!')
        return

    eating = (nx == food_cell)
    blocked = snake_cells if eating else snake_cells[:-1]   # tail cell frees up
    if (nx, nz) in blocked:
        game_over('You hit yourself!')
        return

    new_head = make_segment((nx, nz), 0, len(snake_cells) + 1)
    snake_body.insert(0, new_head)
    snake_cells.insert(0, (nx, nz))

    if eating:
        score += 1
        interval = max(MIN_SPEED, START_SPEED - score * SPEED_STEP)
        update_hud()
        spawn_food()
    else:
        tail = snake_body.pop()
        tail.destroy()
        snake_cells.pop()

    # pop animation on the head
    new_head.scale = Vec3(CELL * 1.35, CELL * 1.35, CELL * 1.35)
    new_head.animate_scale(CELL, duration=0.12, curve=curve.out_expo)

# ----------------------------- engine callbacks ---------------------------
def update(dt):
    global timer
    if food is not None:
        food.rotation_y += 120 * dt
        food.y = 0.55 + sin(time.time() * 4) * 0.12
    if not alive:
        return
    timer += dt
    while timer >= interval:
        timer -= interval
        step()
        if not alive:
            break


def input(key):
    if key in ('up arrow', 'w'):
        queue_direction((0, 1))
    elif key in ('down arrow', 's'):
        queue_direction((0, -1))
    elif key in ('left arrow', 'a'):
        queue_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        queue_direction((1, 0))
    elif key in ('r', 'return', 'space bar'):
        reset()
    elif key == 'escape':
        application.quit()


reset()
app.run()
