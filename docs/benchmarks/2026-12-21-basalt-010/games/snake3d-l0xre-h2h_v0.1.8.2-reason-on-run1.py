from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

# ---------- Board ----------
Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       texture_scale=(GRID, GRID), color=color.rgb(35, 95, 45), y=0)

wall_color = color.rgb(90, 90, 110)
wall_h = 1.0
Entity(model='cube', scale=(GRID + 1, wall_h, 1), origin_y=0, position=(0, 0,  GRID / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 1, wall_h, 1), origin_y=0, position=(0, 0, -GRID / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(1, wall_h, GRID + 1), origin_y=0, position=( GRID / 2 + 0.5, 0, 0), color=wall_color)
Entity(model='cube', scale=(1, wall_h, GRID + 1), origin_y=0, position=(-GRID / 2 - 0.5, 0, 0), color=wall_color)

# ---------- Camera ----------
camera.position = (0, 24, -20)
camera.rotation = (55, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red,
                      origin=(0, 0), enabled=False)

# ---------- Game state ----------
def world_pos(x, z):
    return ((x - GRID / 2 + 0.5), 0.5, (z - GRID / 2 + 0.5))

snake = []          # list of Entities, head first
path = []           # list of (x, z) grid coords, head first
direction = (0, 1)  # +z = away from camera
food_pos = None
food = None
score = 0
game_over = False
move_timer = 0.0
step_time = 0.25

def make_segment(x, z, col):
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
               position=world_pos(x, z), color=col)
    return e

def spawn_food():
    global food_pos, food
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in path]
    if not free:
        return
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, position=world_pos(*food_pos),
                  color=color.red)

def restart():
    global snake, path, direction, score, game_over, move_timer, step_time
    for e in snake:
        destroy(e)
    if food:
        destroy(food)
    snake = []
    path = []
    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):
        z = start_z - i
        path.append((start_x, z))
        snake.append(make_segment(start_x, z, color.lime if i == 0 else color.green))
    direction = (0, 1)
    score = 0
    score_text.text = 'Score: 0'
    game_over = False
    game_over_text.enabled = False
    move_timer = 0.0
    step_time = 0.25
    spawn_food()

def game_over_trigger():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True

def try_direction(new_dir):
    global direction
    dx, dz = new_dir
    # disallow reversing
    if (dx, dz) == (-direction[0], -direction[1]):
        return
    direction = new_dir

def step():
    global food_pos, score, step_time, food
    hx, hz = path[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over_trigger()
        return

    eating = ((nx, nz) == food_pos)

    # self collision (tail cell is free unless we grow)
    body = path if eating else path[:-1]
    if (nx, nz) in body:
        game_over_trigger()
        return

    # move
    path.insert(0, (nx, nz))
    snake.insert(0, make_segment(nx, nz, color.lime))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.06, 0.25 - score * 0.004)  # speed up gradually
        spawn_food()
    else:
        path.pop()
        destroy(snake.pop())

# ---------- Input ----------
def input(key):
    if key in ('up arrow', 'w'):
        try_direction((0, 1))
    elif key in ('down arrow', 's'):
        try_direction((0, -1))
    elif key in ('left arrow', 'a'):
        try_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        try_direction((1, 0))
    elif key == 'r':
        restart()

def update():
    global move_timer
    if food:
        food.rotation_y += time.dt * 90
        food.y = 0.5 + abs(sin(time.time() * 4)) * 0.3
    if not game_over:
        move_timer += time.dt
        if move_timer >= step_time:
            move_timer = 0.0
            step()

restart()
app.run()
