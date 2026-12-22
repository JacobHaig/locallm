from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2

def wx(x): return x - OFF
def wz(z): return z - OFF

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Camera ----------
camera.position = (0, 21, -16)
camera.rotation_x = 53

# ---------- Board ----------
ground = Entity(model='plane', scale=GRID, texture='white_cube',
                texture_scale=(GRID, GRID),
                color=color.from_hex('#2f6e2f'), double_sided=True)

wall_color = color.from_hex('#8a8aa0')
wall_defs = [
    ((0, 0.5, -OFF - 1), (GRID + 2, 1, 1)),
    ((0, 0.5,  OFF + 1), (GRID + 2, 1, 1)),
    ((-OFF - 1, 0.5, 0), (1, 1, GRID + 2)),
    (( OFF + 1, 0.5, 0), (1, 1, GRID + 2)),
]
for pos, scl in wall_defs:
    Entity(model='cube', position=pos, scale=scl, color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.42),
                  scale=1.6, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      position=(0, 0.1), origin=(0, 0), scale=2.5,
                      color=color.red, hidden=True)

# ---------- Game state ----------
snake_cells = []
snake_entities = []
food = None
food_pos = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
timer = 0.0
game_over = False

BASE_INTERVAL = 0.22   # seconds per step at start
MIN_INTERVAL = 0.07
SPEEDUP_PER_FOOD = 0.008

def current_interval():
    return max(MIN_INTERVAL, BASE_INTERVAL - score * SPEEDUP_PER_FOOD)

def cell_free(x, z):
    return (x, z) not in snake_cells

def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if cell_free(x, z)]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, color=color.green,
                  position=(wx(food_pos[0]), 0.5, wz(food_pos[1])))

def make_segment(x, z, is_head=False):
    return Entity(model='cube', scale=0.92,
                  color=color.yellow if is_head else color.from_hex('#3fc43f'),
                  position=(wx(x), 0.5, wz(z)))

def reset():
    global snake_cells, snake_entities, direction, pending_direction
    global score, timer, game_over
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
    snake_cells = [(9, 10), (10, 10), (11, 10)]
    snake_entities = []
    for i, (x, z) in enumerate(snake_cells):
        snake_entities.append(make_segment(x, z, is_head=(i == 0)))
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.hide()
    spawn_food()

def end_game():
    global game_over
    game_over = True
    game_over_text.show()

# ---------- Input ----------
def read_input():
    if held_keys['up arrow'] or held_keys['w']:
        return (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        return (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        return (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        return (1, 0)
    return None

def handle_input():
    global pending_direction
    d = read_input()
    if d and (d[0] != -direction[0] or d[1] != -direction[1]):
        pending_direction = d

# ---------- Snake logic ----------
def step():
    global direction, score, snake_cells

    direction = pending_direction
    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    eating = ((nx, nz) == food_pos)
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if (nx, nz) in body_to_check:
        end_game()
        return

    # move
    snake_cells.insert(0, (nx, nz))
    head = make_segment(nx, nz, is_head=True)
    snake_entities.insert(0, head)
    if snake_entities[1]:
        snake_entities[1].color = color.from_hex('#3fc43f')

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake_cells.pop()
        tail = snake_entities.pop()
        if tail:
            destroy(tail)

# ---------- Main loop ----------
def update():
    global timer
    if game_over:
        if held_keys['r']:
            reset()
        return
    handle_input()
    timer += time.dt
    if timer >= current_interval():
        timer = 0.0
        step()
    if food and not game_over:
        food.y = 0.5 + sin(time.time() * 4) * 0.15
        food.rotation_y += time.dt * 90

reset()
app.run()
