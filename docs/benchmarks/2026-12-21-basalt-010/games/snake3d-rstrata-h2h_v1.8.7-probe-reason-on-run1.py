from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.color = color.rgb(20, 24, 34)

# ---------- Camera ----------
camera.position = (0, 22, -16)
camera.rotation_x = 50
camera.fov = 60

# ---------- Board ----------
def cell_pos(x, z):
    return ((x - (GRID - 1) / 2) * CELL, 0, (z - (GRID - 1) / 2) * CELL)

board = Entity(
    model='plane', scale=(GRID * CELL + 1, 1, GRID * CELL + 1),
    y=-0.05, color=color.rgb(35, 45, 60), texture='white_cube',
    texture_scale=(GRID + 1, GRID + 1)
)

# subtle checker tiles
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='plane', scale=CELL, position=(cell_pos(x, z)[0], 0.01, cell_pos(x, z)[2]),
                   color=color.rgb(42, 54, 70), unlit=True)

# walls
wall_color = color.rgb(90, 110, 150)
half = (GRID * CELL) / 2
Entity(model='cube', scale=(GRID + 0.5, 0.5, 0.5), z=half + 0.25, y=0.2, color=wall_color)
Entity(model='cube', scale=(GRID + 0.5, 0.5, 0.5), z=-half - 0.25, y=0.2, color=wall_color)
Entity(model='cube', scale=(0.5, 0.5, GRID + 0.5), x=half + 0.25, y=0.2, color=wall_color)
Entity(model='cube', scale=(0.5, 0.5, GRID + 0.5), x=-half - 0.25, y=0.2, color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=2.5, color=color.red, origin=(0, 0), enabled=False)

# ---------- Snake ----------
class Segment(Entity):
    def __init__(self, x, z, head=False):
        super().__init__(
            model='cube', scale=CELL * 0.92,
            position=cell_pos(x, z),
            color=color.lime if head else color.green,
            highlight_color=color.white
        )

snake = []
direction = (0, 1)   # (dx, dz); up on screen = +z
pending_dir = direction
direction_queue = []
food = None
score = 0
step_interval = 0.22
timer = 0.0
game_over = False

def random_free_cell():
    occupied = {(s.x_cell, s.z_cell) for s in snake}
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    return random.choice(free) if free else None

def spawn_food():
    global food
    cell = random_free_cell()
    if cell is None:
        return
    x, z = cell
    food = Entity(model='cube', scale=CELL * 0.7, position=cell_pos(x, z),
                  y=CELL * 0.55, color=color.red)

def reset_game():
    global snake, direction, pending_dir, direction_queue, food
    global score, step_interval, timer, game_over
    for s in snake:
        destroy(s)
    if food:
        destroy(food)
    snake = []
    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):
        seg = Segment(start_x - i, start_z, head=(i == 0))
        seg.x_cell = start_x - i
        seg.z_cell = start_z
        snake.append(seg)
    # head is snake[0]
    snake.reverse()
    direction = (0, 1)
    pending_dir = direction
    direction_queue = []
    score = 0
    step_interval = 0.22
    timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()

def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True

def step():
    global score, step_interval, food, direction

    # consume queued direction
    while direction_queue:
        nxt = direction_queue.pop(0)
        if (nxt[0] != -direction[0] or nxt[1] != -direction[1]) and nxt != direction:
            direction = nxt
            break

    head = snake[0]
    nx = head.x_cell + direction[0]
    nz = head.z_cell + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    # self collision (tail cell will move away unless growing, but keep it simple)
    for s in snake:
        if s.x_cell == nx and s.z_cell == nz:
            end_game()
            return

    # new head
    new_head = Segment(nx, nz, head=True)
    new_head.x_cell = nx
    new_head.z_cell = nz
    head.color = color.green
    snake.insert(0, new_head)

    # eat food?
    if food and nx == int(food.x_cell) and nz == int(food.z_cell):
        destroy(food)
        food = None
        score += 1
        score_text.text = f'Score: {score}'
        step_interval = max(0.07, 0.22 - score * 0.005)
        spawn_food()
        remove(snake.pop())  # grow: skip tail removal this step
    else:
        remove(snake.pop())

def input(key):
    global direction_queue
    if game_over:
        if key == 'r':
            reset_game()
        return
    mapping = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        last = direction_queue[-1] if direction_queue else direction
        new = mapping[key]
        # prevent reversing into yourself and ignore duplicates
        if new != last and (new[0] != -last[0] or new[1] != -last[1]):
            direction_queue.append(new)

def update():
    global timer
    if game_over:
        return
    timer += time.dt
    if timer >= step_interval:
        timer -= step_interval
        step()
    if food:
        food.rotation_y += time.dt * 120
        food.y = CELL * 0.55 + sin(time.time() * 4) * 0.1

reset_game()
app.run()
