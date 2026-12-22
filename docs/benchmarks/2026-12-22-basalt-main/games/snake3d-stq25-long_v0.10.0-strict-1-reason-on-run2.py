from ursina import *
import random

# ---------------------------------------------------------------
# 3D Snake - single file, Ursina engine
# ---------------------------------------------------------------

GRID = 20          # 20 x 20 board
CELL = 1.0         # size of one cell
OFF = (GRID - 1) / 2.0
SEG = (0.9, 0.9, 0.9)

app = Ursina()
Window.title = '3D Snake'
camera.position = (0, 23, -23)
camera.rotation_x = 45
camera.fov = 60
mouse.enabled = False


def cell_pos(cx, cz, y=0.5):
    """grid coords -> world position"""
    return Vec3((cx - OFF) * CELL, y, (cz - OFF) * CELL)


# ---------------- board visuals ----------------
floor = Entity(model='cube', scale=(GRID + 1, 0.5, GRID + 1),
               position=(0, -0.26, 0), color=Color(70, 115, 70))

for i in range(GRID + 1):
    Entity(model='cube', scale=(0.03, 0.02, GRID + 1),
           position=(-OFF - 0.5 + i, 0.01, 0), color=Color(45, 75, 45))
    Entity(model='cube', scale=(GRID + 1, 0.02, 0.03),
           position=(0, 0.01, -OFF - 0.5 + i), color=Color(45, 75, 45))

wall = Color(130, 130, 145)
edge = OFF + 0.6
Entity(model='cube', scale=(GRID + 2, 0.4, 0.4), position=(0, 0.2, -edge), color=wall)
Entity(model='cube', scale=(GRID + 2, 0.4, 0.4), position=(0, 0.2, edge), color=wall)
Entity(model='cube', scale=(0.4, 0.4, GRID + 2), position=(-edge, 0.2, 0), color=wall)
Entity(model='cube', scale=(0.4, 0.4, GRID + 2), position=(edge, 0.2, 0), color=wall)

# ---------------- UI ----------------
score_text = Text('', position=(-0.86, 0.43), scale=2, color=color.white)
hint_text = Text('Arrows / WASD to steer   |   P pause   |   R restart   |   ESC quit',
                 position=(-0.6, -0.44), scale=1.6, color=Color(230, 230, 230))
status = Text('', position=(-0.4, 0.0), scale=2.4, color=Color(255, 90, 90))

# ---------------- game state ----------------
snake = []
segments = []
food = None
food_pos = (0, 0)
direction = (1, 0)
pending = None
score = 0
alive = True
paused = False
timer = 0


def interval():
    """seconds per step - gets faster as the score grows"""
    return max(0.065, 0.20 - score * 0.005)


def spawn_food():
    global food, food_pos
    taken = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
    if not free:
        food_pos = (-1, -1)
        if food is not None:
            destroy(food)
            food = None
        win()
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=Color(230, 60, 60))
    food.position = cell_pos(*food_pos)
    food.rotation_y = 0


def reset():
    global snake, direction, pending, score, alive, paused, timer, food
    for s in segments:
        destroy(s)
    segments.clear()
    if food is not None:
        destroy(food)
        food = None

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending = None
    score = 0
    alive = True
    paused = False
    timer = 0

    for i, p in enumerate(snake):
        col = Color(190, 255, 120) if i == 0 else Color(60, 190, 90)
        segments.append(Entity(model='cube', scale=SEG, color=col,
                               position=cell_pos(*p)))

    status.text = ''
    spawn_food()
    score_text.text = 'Score: 0   Speed: {:.1f}'.format(1 / interval())


def die():
    global alive
    alive = False
    segments[0].color = Color(220, 60, 60)
    status.text = 'GAME OVER      press R to restart'


def win():
    global alive
    alive = False
    status.text = 'YOU FILLED THE BOARD - YOU WIN!      press R to restart'


def step():
    global direction, pending, snake, score

    if pending is not None:
        direction = pending
        pending = None

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]
    eating = (nx, nz) == food_pos
    body = snake if eating else snake[:-1]      # tail cell frees up when not eating

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
        die()
        return

    snake.insert(0, (nx, nz))

    if eating:
        score += 1
        segments.append(Entity(model='cube', scale=SEG, color=Color(60, 190, 90),
                               position=cell_pos(*snake[-1])))
        spawn_food()
    else:
        snake.pop()

    for i, seg in enumerate(segments):
        seg.position = cell_pos(*snake[i])

    score_text.text = 'Score: {}   Speed: {:.1f}'.format(score, 1 / interval())


def try_turn(d):
    global pending
    cur = pending if pending is not None else direction
    if d == cur or d == (-cur[0], -cur[1]):
        return
    pending = d


def input(key):
    if key in ('up arrow', 'w'):
        try_turn((0, 1))
    elif key in ('down arrow', 's'):
        try_turn((0, -1))
    elif key in ('left arrow', 'a'):
        try_turn((-1, 0))
    elif key in ('right arrow', 'd'):
        try_turn((1, 0))
    elif key == 'r':
        reset()
    elif key == 'p':
        global paused
        if alive:
            paused = not paused
            status.text = 'PAUSED' if paused else ''
    elif key == 'escape':
        application.quit()


def update():
    global timer

    if food is not None:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + sin(time.time() * 4) * 0.1

    if not alive or paused:
        return

    timer += time.dt
    if timer < interval():
        return
    timer = 0
    step()


reset()
app.run()
