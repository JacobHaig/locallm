from ursina import *

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# ---------- Camera ----------
camera.position = (0, 24, 20)
camera.rotation = (52, 0, 0)
camera.fov = 60

# ---------- Helpers ----------
def world(x, y):
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)

# ---------- Environment ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.dark_gray, texture='white_cube', texture_scale=(GRID, GRID))

def make_wall(x, y, sx, sz):
    return Entity(model='cube', scale=(sx, 1.2, sz), position=(x, 0.6, y), color=color.maroon)

half = GRID / 2
walls = [
    make_wall(0, -half - 0.5, GRID + 2, 1),
    make_wall(0,  half + 0.5, GRID + 2, 1),
    make_wall(-half - 0.5, 0, 1, GRID + 2),
    make_wall( half + 0.5, 0, 1, GRID + 2),
]

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.6, color=color.white)
game_over_text = Text(text='', position=(0, 0.5), scale=4, color=color.red, anchor='center', enabled=False)

# ---------- Game state ----------
snake_entities = []
snake_cells = []
direction = (1, 0)
pending_dir = None
food = None
score = 0
game_over = False
step_timer = 0.0
start_time = 0.18

def step_interval():
    return max(0.055, start_time - score * 0.004)

def add_segment(x, y, is_head=False):
    c = color.lerp(color.green, color.dark_green, min(len(snake_entities) / 10, 1.0))
    if is_head:
        c = color.green
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95), position=world(x, y), color=c)
    snake_entities.insert(0, e)
    snake_cells.insert(0, (x, y))
    return e

def spawn_food():
    global food
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake_cells]
    if not free:
        end_game()
        return
    x, y = random.choice(free)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=world(x, y),
                  color=color.red, texture='white_cube')
    food.cell = (x, y)

def reset_game():
    global snake_entities, snake_cells, direction, pending_dir, food
    global score, game_over, step_timer
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
        food = None
    snake_entities = []
    snake_cells = []
    direction = (1, 0)
    pending_dir = None
    score = 0
    game_over = False
    step_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    cx, cy = GRID // 2, GRID // 2
    add_segment(cx, cy, is_head=True)
    add_segment(cx - 1, cy)
    add_segment(cx - 2, cy)
    spawn_food()

def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True

def opposite(d):
    return (-d[0], -d[1])

def step():
    global direction, pending_dir, score
    if pending_dir is not None and pending_dir != opposite(direction):
        direction = pending_dir
    pending_dir = None

    hx, hy = snake_cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return

    eating = food is not None and (nx, ny) == food.cell
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if (nx, ny) in body_to_check:
        end_game()
        return

    # move: add new head
    add_segment(nx, ny, is_head=True)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        food = None
        spawn_food()
    else:
        tail = snake_entities.pop()
        destroy(tail)
        snake_cells.pop()

# ---------- Input ----------
def input(key):
    global pending_dir
    if key in ('r',):
        if game_over:
            reset_game()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        pending_dir = (0, 1)
    elif key in ('down arrow', 's'):
        pending_dir = (0, -1)
    elif key in ('left arrow', 'a'):
        pending_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        pending_dir = (1, 0)

# ---------- Main loop ----------
def update():
    global step_timer
    # animate food
    if food and not None:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + math.sin(time.time() * 5) * 0.15

    if game_over:
        return

    step_timer += time.dt
    interval = step_interval()
    while step_timer >= interval and not game_over:
        step_timer -= interval
        step()

reset_game()
app.run()
