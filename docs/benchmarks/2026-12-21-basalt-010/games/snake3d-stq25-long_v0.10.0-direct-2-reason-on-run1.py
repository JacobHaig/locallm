from ursina import *
import random

GRID = 20
BASE_SPEED = 0.20      # seconds per step at score 0
MIN_SPEED = 0.06       # fastest step interval

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Camera: looking down at an angle ----------
camera.position = (0, 20, -16)
camera.rotation = (52, 0, 0)

DirectionalLight(rotation=(30, -40, 0))

# ---------- Board and walls ----------
board = Entity(model='plane', scale=(GRID, GRID),
               position=(0, -0.02, 0), color=color.hex('#2f4f2f'))

half = GRID / 2
for pos, scale in [((0, 0.5, -half - 0.5), (GRID + 2, 1, 1)),
                   ((0, 0.5,  half + 0.5), (GRID + 2, 1, 1)),
                   ((-half - 0.5, 0.5, 0), (1, 1, GRID + 2)),
                   (( half + 0.5, 0.5, 0), (1, 1, GRID + 2))]:
    Entity(model='cube', position=pos, scale=scale, color=color.brown.dark)

# ---------- UI ----------
score_text = Text('Score: 0', position=(-0.85, 0.45), scale=1.4,
                  color=color.white)
status_text = Text('', origin=(-0.5, 0.5), position=(0, 0), scale=2,
                   color=color.red)
status_text.enabled = False

# ---------- Game state ----------
def world(cell):
    return (cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)

snake_cells = []       # list of (x, z) grid cells, head first
snake_entities = []    # cube entities, parallel to snake_cells
direction = (1, 0)     # current movement direction (dx, dz)
pending = (1, 0)       # next direction from input
food_pos = None
food = Entity(model='cube', scale=0.8, color=color.red)
score = 0
alive = True
move_timer = 0.0

def add_segment_entity():
    snake_entities.append(Entity(model='cube', scale=(0.9, 0.9, 0.9)))

def sync_snake():
    for i, e in enumerate(snake_entities):
        e.position = world(snake_cells[i])
        e.color = color.lime if i == 0 else color.green

def spawn_food():
    global food_pos
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        game_over('YOU WIN! Press R to restart')
        return
    food_pos = random.choice(free)
    food.position = world(food_pos)

def game_over(msg='GAME OVER — press R to restart'):
    global alive
    alive = False
    status_text.text = msg
    status_text.enabled = True

def restart():
    global snake_cells, direction, pending, score, alive, move_timer
    for e in list(snake_entities):
        e.destroy()
    snake_entities.clear()
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending = (1, 0)
    score = 0
    alive = True
    move_timer = 0.0
    for _ in snake_cells:
        add_segment_entity()
    sync_snake()
    spawn_food()
    score_text.text = 'Score: 0'
    status_text.enabled = False

def step():
    global direction, pending, alive, score
    direction = pending
    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall or self collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in snake_cells:
        game_over()
        return

    snake_cells.insert(0, (nx, nz))

    if (nx, nz) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment_entity()   # snake grows
        spawn_food()
    else:
        snake_cells.pop()
        snake_entities.pop().destroy()

    sync_snake()

# ---------- Input ----------
def input(key):
    global pending, alive
    dirs = {
        'up arrow':    (0, 1),  'w': (0, 1),
        'down arrow':  (0, -1), 's': (0, -1),
        'left arrow':  (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0),  'd': (1, 0),
    }
    if key == 'r':
        restart()
        return
    if not alive or key not in dirs:
        return
    new = dirs[key]
    # forbid reversing into yourself
    if new[0] == -direction[0] and new[1] == -direction[1]:
        return
    pending = new

# ---------- Main loop ----------
def update():
    global move_timer
    if alive:
        speed = max(MIN_SPEED, BASE_SPEED - score * 0.006)
        move_timer += time.dt
        if move_timer >= speed:
            move_timer = 0.0
            step()
        food.rotation_y += time.dt * 120
        food.rotation_x += time.dt * 60

restart()
app.run()
