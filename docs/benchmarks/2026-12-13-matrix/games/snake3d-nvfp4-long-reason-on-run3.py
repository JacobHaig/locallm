from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# ---------- Camera looking down at an angle ----------
camera.position = (0, 24, -18)
camera.look_at(Vec3(0, 0, 0))

# ---------- Board ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), y=-0.05,
               color=color(70, 90, 70))
wall = color(40, 40, 50)
off = GRID / 2 + 0.5
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0, -off), color=wall)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0, off), color=wall)
Entity(model='cube', scale=(1, 1, GRID), position=(-off, 0, 0), color=wall)
Entity(model='cube', scale=(1, 1, GRID), position=(off, 0, 0), color=wall)

# ---------- UI ----------
score_text = Text('Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text('GAME OVER\nPress R to restart', origin=(0, 0), scale=3,
                      color=color.red, enabled=False)

def cell_pos(x, z):
    return (x - GRID / 2 + 0.5, 0.45, z - GRID / 2 + 0.5)

def make_segment(x, z, c):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                  position=cell_pos(x, z), color=c)

# ---------- Game state ----------
snake = []
segments = []
food_entity = None
food = None
direction = (1, 0)
pending_dir = None
score = 0
interval = 0.22
timer = 0
game_over = False

def spawn_food():
    global food, food_entity
    free = [(i, j) for i in range(GRID) for j in range(GRID)
            if (i, j) not in snake]
    food = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = make_segment(food[0], food[1], color(220, 50, 50))

def new_game():
    global snake, segments, direction, pending_dir, score, interval, timer
    global game_over, food_entity
    for s in segments:
        destroy(s)
    if food_entity:
        destroy(food_entity)
    snake = [(10, 10), (9, 10), (8, 10)]
    segments = [make_segment(x, z, color(60, 200, 60)) for x, z in snake]
    segments[0].color = color(120, 255, 120)
    direction = (1, 0)
    pending_dir = None
    score = 0
    interval = 0.22
    timer = 0
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    spawn_food()

def game_over_now():
    global game_over
    game_over = True
    game_over_text.enabled = True

def step():
    global snake, segments, direction, pending_dir, score, interval
    global food_entity

    if pending_dir and pending_dir != (-direction[0], -direction[1]):
        direction = pending_dir
    pending_dir = None

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over_now()
        return

    eaten = ((nx, nz) == food)
    body = snake if eaten else snake[:-1]
    if (nx, nz) in body:
        game_over_now()
        return

    snake.insert(0, (nx, nz))
    if eaten:
        segments.append(make_segment(nx, nz, color(60, 200, 60)))
        score += 1
        interval = max(0.08, interval * 0.96)
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        destroy(segments.pop())

    for ent, (x, z) in zip(segments, snake):
        ent.position = cell_pos(x, z)

# ---------- Input ----------
def on_key_press(key, mod):
    global pending_dir, game_over
    if key == 'r':
        new_game()
        return
    if game_over:
        return
    mapping = {
        'right arrow': (1, 0), 'd': (1, 0),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
    }
    if key in mapping:
        pending_dir = mapping[key]

# ---------- Main loop ----------
def update():
    global timer
    if game_over:
        return
    timer += time.dt
    if timer >= interval:
        timer = 0
        step()

new_game()
app.run()
