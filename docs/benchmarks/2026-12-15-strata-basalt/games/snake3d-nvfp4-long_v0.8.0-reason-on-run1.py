from ursina import *
import random

GRID_SIZE = 20
HALF = GRID_SIZE / 2
START_SPEED = 3.0   # steps per second
SPEED_INC = 0.12
MAX_SPEED = 9.0

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background.color = color.rgb(18, 18, 28)

# ---------- environment ----------
board = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               color=color.hex(0x2d5a2d), position=(0, 0, 0), double_sided=True)

for i in range(GRID_SIZE + 1):
    p = -HALF + i
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.035), position=(0, 0.02, p),
           color=color.dark_gray, unlit=True)
    Entity(model='cube', scale=(0.035, 0.02, GRID_SIZE), position=(p, 0.02, 0),
           color=color.dark_gray, unlit=True)

w = GRID_SIZE / 2 + 0.5
wall_col = color.hex(0x555566)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.5, 1), position=(0, 0.75, -w), color=wall_col)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.5, 1), position=(0, 0.75,  w), color=wall_col)
Entity(model='cube', scale=(1, 1.5, GRID_SIZE), position=(-w, 0.75, 0), color=wall_col)
Entity(model='cube', scale=(1, 1.5, GRID_SIZE), position=( w, 0.75, 0), color=wall_col)

camera.position = (0, 24, -18)
camera.rotation = (53, 0, 0)

score_text = Text(parent=camera, text='', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text   = Text(parent=camera, text='', position=(-0.28, 0.05), scale=3, color=color.orange)
hint_text  = Text(parent=camera, text='Arrows / WASD to steer', position=(-0.85, -0.45),
                  scale=1.4, color=color.gray)

def cell_pos(gx, gy):
    return Vec3(gx - HALF + 0.5, 0.5, gy - HALF + 0.5)

# ---------- game state ----------
snake_cells = []
snake_entities = []
food = None
food_pos = None
direction = (1, 0)
pending = (1, 0)
score = 0
speed = START_SPEED
timer = 0.0
alive = True

def add_segment(cell):
    e = Entity(model='cube', scale=0.9, position=cell_pos(*cell), color=color.green)
    snake_entities.append(e)
    return e

def spawn_food():
    global food, food_pos
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
            if (x, y) not in snake_cells]
    if not free:
        food_pos = None
        game_over('YOU WIN!  press R to restart')
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=cell_pos(*food_pos),
                  color=color.red, y_offset_note=None) if food is None else food
    if food_pos:
        food.position = cell_pos(*food_pos)
        food.enabled = True

def reset():
    global snake_cells, snake_entities, food, food_pos, direction, pending
    global score, speed, timer, alive
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food is not None:
        destroy(food)
    food = None
    food_pos = None
    direction = (1, 0)
    pending = (1, 0)
    score = 0
    speed = START_SPEED
    timer = 0.0
    alive = True
    msg_text.text = ''
    for cell in [(3, 10), (2, 10), (1, 10)]:
        snake_cells.append(cell)
    for cell in [(1, 10), (2, 10), (3, 10)]:
        add_segment(cell)
    snake_entities[-1].color = color.lime
    spawn_food()
    score_text.text = f'Score: {score}'

def game_over(msg='GAME OVER  —  press R to restart'):
    global alive
    alive = False
    msg_text.text = msg

def try_turn(nd):
    global pending
    if nd[0] == -direction[0] and nd[1] == -direction[1]:
        return
    pending = nd

def step():
    global direction, score, speed, alive
    direction = pending
    hx, hy = snake_cells[-1]
    nx, ny = hx + direction[0], hy + direction[1]

    out_of_bounds = nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE
    eaten = (nx, ny) == food_pos
    body = snake_cells if eaten else snake_cells[:-1]

    if out_of_bounds or (nx, ny) in body:
        game_over()
        return

    snake_cells.append((nx, ny))
    head = add_segment((nx, ny))
    head.color = color.lime

    if eaten:
        score += 1
        speed = min(MAX_SPEED, speed + SPEED_INC)
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        old = snake_entities.pop(0)
        destroy(old)
        snake_cells.pop(0)

def update():
    global timer
    if food is not None:
        food.rotation.y += time.dt * 120
        food.rotation.x += time.dt * 60
        s = 0.8 + 0.1 * abs(sin(time.time() * 5))
        food.scale = Vec3(s, s, s)
    if not alive:
        return
    timer += time.dt
    if timer >= 1.0 / speed:
        timer -= 1.0 / speed
        step()

def input(key):
    if key == 'r':
        reset()
        return
    if not alive:
        return
    if key in ('up arrow', 'w'):
        try_turn((0, 1))
    elif key in ('down arrow', 's'):
        try_turn((0, -1))
    elif key in ('left arrow', 'a'):
        try_turn((-1, 0))
    elif key in ('right arrow', 'd'):
        try_turn((1, 0))

reset()
app.run()
