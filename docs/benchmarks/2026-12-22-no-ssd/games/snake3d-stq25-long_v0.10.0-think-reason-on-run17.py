from ursina import *
import random

# ---------------------------------------------------------------- settings
GRID       = 20          # board is GRID x GRID cells
HALF       = (GRID - 1) / 2.0
BASE_STEP  = 0.20        # seconds per snake step at score 0
MIN_STEP   = 0.06        # fastest allowed step time
STEP_GAIN  = 0.007       # seconds shaved off per point (speed increases)

HEAD_COLOR   = color.azure
BODY_COLOR   = color.green
FOOD_COLOR   = color.orange_red
WALL_COLOR   = color.rgb(70, 80, 100)
FLOOR_COLOR  = color.rgb(38, 58, 44)
LINE_COLOR   = color.rgb(70, 110, 85)


def cell_to_world(x, z):
    """grid cell (x, z) -> world position"""
    return Vec3(x - HALF, 0.5, z - HALF)


# ---------------------------------------------------------------- app / camera
app = Ursina()

window.title = '3D Snake'
window.color = color.rgb(14, 16, 24)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 20, -20)
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    pass

# ---------------------------------------------------------------- board
Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
       color=FLOOR_COLOR, collider='box')

for k in range(GRID + 1):
    p = k - HALF - 0.5
    Entity(model='cube', scale=(GRID, 0.02, 0.06), position=(0, 0.02, p), color=LINE_COLOR)
    Entity(model='cube', scale=(0.06, 0.02, GRID), position=(p, 0.02, 0), color=LINE_COLOR)

Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -(HALF + 1)), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, (HALF + 1)),  color=WALL_COLOR)
Entity(model='cube', scale=(1, 1, GRID),     position=(-(HALF + 1), 0.5, 0), color=WALL_COLOR)
Entity(model='cube', scale=(1, 1, GRID),     position=((HALF + 1), 0.5, 0),  color=WALL_COLOR)

# ---------------------------------------------------------------- ui
score_text = Text(text='Score: 0', position=(-0.86, 0.45), scale=1.6,
                  color=color.white, anchor_x='left')
speed_text = Text(text='Speed: 1.0', position=(0.86, 0.45), scale=1.2,
                  color=color.light_gray, anchor_x='right', anchor_y='top')
hint_text  = Text(text='Arrows / WASD to steer     R to restart',
                  position=(-0.86, -0.45), scale=1.1, color=color.gray, anchor_x='left')
over_text  = Text(text='GAME OVER\nPress  R  to restart', position=(0, 0),
                  scale=2.6, color=color.red, enabled=False)


def step_time():
    return max(MIN_STEP, BASE_STEP - STEP_GAIN * score)


# ---------------------------------------------------------------- game state
snake       = []      # list of entities, head first
cells       = []      # list of (x, z), head first
current_dir = (1, 0)
pending_dir = None
food        = None
food_cell   = None
score       = 0
game_over   = False
step_timer  = 0.0


def add_segment(x, z):
    ent = Entity(model='cube', scale=0.9, position=cell_to_world(x, z), color=BODY_COLOR)
    snake.append(ent)
    cells.append((x, z))
    return ent


def free_cells():
    used = set(cells)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in used]


def spawn_food():
    global food, food_cell
    options = free_cells()
    if not options:                      # board is full -> you win
        end_game('YOU WIN!\nPress  R  to restart')
        return
    food_cell = random.choice(options)
    if food is None:
        food = Entity(model='cube', scale=0.85, color=FOOD_COLOR)
    food.position = cell_to_world(*food_cell)


def end_game(message='GAME OVER\nPress  R  to restart'):
    global game_over
    if game_over:
        return
    game_over = True
    if snake:
        snake[0].color = color.red
    over_text.text = message
    over_text.enabled = True


def reset_game():
    global score, game_over, current_dir, pending_dir, step_timer
    for ent in snake:
        destroy(ent)
    snake.clear()
    cells.clear()

    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):                    # length 3, heading right
        add_segment(start_x - i, start_z)

    snake[0].color = HEAD_COLOR
    current_dir = (1, 0)
    pending_dir = None
    score = 0
    game_over = False
    step_timer = 0.0
    over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: {:.1f}'.format(1.0 / BASE_STEP)
    spawn_food()


def queue_direction(dx, dz):
    global pending_dir
    last = pending_dir if pending_dir else current_dir
    if dx == -last[0] and dz == -last[1]:   # no 180 degree turns
        return
    pending_dir = (dx, dz)


def do_step():
    global current_dir, pending_dir, score

    if pending_dir:
        current_dir = pending_dir
        pending_dir = None

    hx, hz = cells[0]
    nx, nz = hx + current_dir[0], hz + current_dir[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):     # wall
        end_game()
        return

    eats = (nx, nz) == food_cell
    body = cells if eats else cells[:-1]            # tail leaves before head arrives
    if (nx, nz) in body:                            # self collision
        end_game()
        return

    add_segment(nx, nz)
    if len(snake) > 1:
        snake[0].color = HEAD_COLOR
        snake[1].color = BODY_COLOR

    if eats:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        speed_text.text = 'Speed: {:.1f}'.format(1.0 / step_time())
        spawn_food()
    else:
        destroy(snake.pop())
        cells.pop()


# ---------------------------------------------------------------- input
def input(key):
    if key in ('up arrow', 'w'):
        queue_direction(0, 1)
    elif key in ('down arrow', 's'):
        queue_direction(0, -1)
    elif key in ('left arrow', 'a'):
        queue_direction(-1, 0)
    elif key in ('right arrow', 'd'):
        queue_direction(1, 0)
    elif key == 'r':
        reset_game()


# ---------------------------------------------------------------- main loop
def update():
    if game_over:
        return

    step_timer += time.dt
    if step_timer >= step_time():
        step_timer = 0.0
        do_step()

    if food is not None:
        food.rotation_y += 110 * time.dt
        food.rotation_x += 55 * time.dt


reset_game()
app.run()
