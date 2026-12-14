from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.borderless = False

# ---------- Environment ----------
Entity('square', scale=(GRID, 1, GRID), y=-0.5, color=color.rgb(30, 90, 40), texture='white_cube', double_sided=True)
grid_lines = Grid(20, 1, GRID, color=color.rgb(60, 130, 70), scale=1)
grid_lines.y = 0.01

wall_color = color.rgb(80, 80, 90)
Entity('cube', position=(0, 0.5, -GRID / 2), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity('cube', position=(0, 0.5, GRID / 2), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity('cube', position=(-GRID / 2, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)
Entity('cube', position=(GRID / 2, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)

camera.position = (0, 22, -20)
camera.rotation = (52, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0.0), scale=3, color=color.red, origin=(0, 0))

# ---------- Helpers ----------
def cell_pos(c):
    return ((c[0] - GRID / 2 + 0.5) * CELL, 0.5, (c[1] - GRID / 2 + 0.5) * CELL)

def new_segment(c, col):
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95), position=cell_pos(c), color=col)
    return e

# ---------- Game state ----------
snake = []
snake_cells = []
snake_entities = []
food = None
direction = Vec3(1, 0, 0)
pending_dirs = []
timer = 0.0
interval = 0.35
score = 0
game_over = False

def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    if not free:
        return
    c = random.choice(free)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=cell_pos(c), color=color.red)
    food.cell = c

def reset():
    global snake, snake_cells, snake_entities, direction, pending_dirs, timer, interval
    global score, game_over, food
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
        food = None
    snake_cells = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = Vec3(1, 0, 0)
    pending_dirs = []
    interval = 0.35
    score = 0
    game_over = False
    timer = 0.0
    game_over_text.text = ''
    snake_entities = []
    for i, c in enumerate(snake_cells):
        col = color.lime if i == 0 else color.rgb(0, 180, 60)
        snake_entities.append(new_segment(c, col))
    score_text.text = 'Score: 0'
    speed_text.text = ''
    spawn_food()

def step():
    global direction, pending_dirs, interval, score, game_over, timer
    # apply a queued direction
    while pending_dirs:
        d = pending_dirs.pop(0)
        if not (d.x == -direction.x and d.z == -direction.z) and not (d.x == direction.x and d.z == direction.z):
            direction = d
            break

    head = snake_cells[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    hit_wall = not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID)
    hit_self = new_head in snake_cells
    if hit_wall or hit_self:
        game_over = True
        game_over_text.text = 'GAME OVER — press R to restart'
        return

    eating = (food is not None and new_head == food.cell)

    snake_cells.insert(0, new_head)
    seg = new_segment(new_head, color.lime)
    snake_entities.insert(0, seg)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(0.08, 0.35 - score * 0.01)
        speed_text.text = f'Speed: {1.0/interval:.1f} steps/s'
        destroy(food)
        food = None
        spawn_food()
    else:
        # remove tail
        old = snake_entities.pop()
        destroy(old)
        snake_cells.pop()

    # refresh colors
    for i, e in enumerate(snake_entities):
        e.color = color.lime if i == 0 else color.rgb(0, 180, 60)

def try_turn(d):
    if game_over:
        return
    last = pending_dirs[-1] if pending_dirs else direction
    if not (d.x == -last.x and d.z == -last.z):
        if len(pending_dirs) < 2:
            pending_dirs.append(d)

def input(key):
    if key in ('up arrow', 'w'):
        try_turn(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        try_turn(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        try_turn(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        try_turn(Vec3(1, 0, 0))
    elif key == 'r':
        reset()

def update():
    global timer
    if game_over:
        return
    timer -= time.dt
    if timer <= 0:
        timer = interval
        step()

reset()
app.run()
