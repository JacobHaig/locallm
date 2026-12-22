from ursina import *
import random

GRID = 20          # 20x20 board
CELL = 1           # size of one cell
BASE_SPEED = 0.22  # seconds per step at start
MIN_SPEED = 0.07   # fastest step interval
SPEED_STEP = 0.006 # how much faster per food eaten

app = Ursina()
window.title = '3D Snake'
window.size = (1000, 750)
hold_keys = False  # single key press events (no key repeat spam)

# ---------- Scene ----------
Entity(color=color.rgb(20, 20, 30), scale=1000, position=backgroundPosition,
       lookAt=camera, unlit=True, ignore_dist_cull=True)

floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1,
               color=color.rgb(30, 90, 40), texture='white_cube',
               texture_scale=(GRID, GRID))

# simple grid lines
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(p, 0.01, 0),
           color=color.rgb(20, 60, 30), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.01, p),
           color=color.rgb(20, 60, 30), unlit=True)

# walls
wall_color = color.rgb(120, 80, 40)
Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.4), position=(0, 0.3,  GRID / 2 + 0.2), color=wall_color)
Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.4), position=(0, 0.3, -GRID / 2 - 0.2), color=wall_color)
Entity(model='cube', scale=(0.4, 0.6, GRID + 0.4), position=( GRID / 2 + 0.2, 0.3, 0), color=wall_color)
Entity(model='cube', scale=(0.4, 0.6, GRID + 0.4), position=(-GRID / 2 - 0.2, 0.3, 0), color=wall_color)

# camera looking down at an angle
camera.position = (0, 20, -17)
camera.look_at(Vec3(0, 0, 1))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.1,
                  color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)

# ---------- Helpers ----------
def grid_pos(cell):
    """Convert (x, y) grid coordinates to world position."""
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

def occupied_cells():
    return set(snake_cells)

# ---------- Game state ----------
snake_cells = []
snake_entities = []
direction = Vec3(1, 0, 0)
pending_direction = Vec3(1, 0, 0)
food = None
score = 0
move_interval = BASE_SPEED
move_timer = 0.0
game_over = False

def make_snake_segment(cell, head=False):
    e = Entity(model='cube', scale=0.9, position=grid_pos(cell),
               color=color.lime if head else color.green)
    return e

def spawn_food():
    global food
    free = [c for c in ((x, y) for x in range(GRID) for y in range(GRID))
            if c not in occupied_cells()]
    if not free:
        end_game('YOU WIN!')
        return
    cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, position=grid_pos(cell),
                      color=color.red)
        food.y = 0.5
    else:
        food.position = grid_pos(cell)

def reset_game():
    global snake_cells, snake_entities, direction, pending_direction, score
    global move_interval, move_timer, game_over, food

    for e in snake_entities:
        destroy(e)
    if food is not None:
        destroy(food)
        food = None

    snake_cells = [(GRID // 2 + i, GRID // 2) for i in range(-2, 1)]
    direction = Vec3(1, 0, 0)
    pending_direction = Vec3(1, 0, 0)
    snake_entities = [make_snake_segment(c, head=(i == len(snake_cells) - 1))
                      for i, c in enumerate(snake_cells)]
    score = 0
    move_interval = BASE_SPEED
    move_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    update_ui()
    spawn_food()

def update_ui():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {1.0 / move_interval:.1f} steps/s'

def set_direction(new_dir):
    # ignore direct reversal
    if new_dir + direction == Vec3(0, 0, 0):
        return
    global pending_direction
    pending_direction = new_dir

def end_game(msg):
    global game_over
    game_over = True
    game_over_text.text = msg
    game_over_text.enabled = True

def step():
    global direction, pending_direction, score, move_interval, food

    direction = pending_direction
    head = snake_cells[-1]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game('GAME OVER')
        return
    # self collision (tail cell will move away, so exclude it unless growing)
    body_to_check = snake_cells if new_head == food_pos() else snake_cells[:-1]
    if new_head in body_to_check:
        end_game('GAME OVER')
        return

    growing = (new_head == food_pos())

    # move: add new head segment, remove tail if not growing
    new_seg = make_snake_segment(new_head, head=True)
    snake_entities[-1].color = color.green
    new_seg.color = color.lime
    snake_entities.append(new_seg)
    snake_cells.append(new_head)
    if not growing:
        old = snake_entities.pop(0)
        snake_cells.pop(0)
        destroy(old)

    if growing:
        score += 1
        move_interval = max(MIN_SPEED, move_interval - SPEED_STEP)
        update_ui()
        spawn_food()

def food_pos():
    if food is None:
        return None
    x = int(food.position.x + GRID / 2 - 0.5)
    z = int(food.position.z + GRID / 2 - 0.5)
    return (x, z)

# ---------- Input ----------
def input(key):
    if key in ('up arrow', 'w'):
        set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        reset_game()

# ---------- Main loop ----------
def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        step()

reset_game()
app.run()
