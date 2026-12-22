from ursina import *
import random
import math

# ==========================================================
#  3D SNAKE  -  single file, Ursina engine (pip install ursina)
# ==========================================================

GRID = 20                       # 20 x 20 board
CELL = 1.0                      # world size of one cell
HALF = (GRID - 1) / 2.0         # cells run from -9.5 .. 9.5
BOARD = GRID * CELL

START_DELAY = 0.20              # seconds per step at the start
MIN_DELAY = 0.065               # top speed
SPEED_STEP = 0.006              # speed gain per apple

app = Ursina()
window.title = '3D Snake - Arrows / WASD to steer, R to restart'
scene.background_color = color.Color(15, 19, 33)

# ------------------------- camera (looking down at an angle) -------------------------
camera.position = (0, 24, -24)
camera.rotation_x = 45

# ------------------------- board, grid lines, walls -------------------------
Entity(model='cube', position=(0, -0.5, 0), scale=(BOARD, 1, BOARD),
       color=color.Color(26, 64, 42))

LINE_COLOR = color.Color(38, 92, 60)
for i in range(GRID + 1):
    p = (i - GRID / 2.0) * CELL
    Entity(model='cube', position=(p, 0.03, 0), scale=(0.05, 0.06, BOARD), color=LINE_COLOR)
    Entity(model='cube', position=(0, 0.03, p), scale=(BOARD, 0.06, 0.05), color=LINE_COLOR)

WALL_COLOR = color.Color(112, 88, 64)
for pos, sc in [((-BOARD / 2 - 0.5, 0.5, 0), (1, 1, BOARD + 2)),
                ((BOARD / 2 + 0.5, 0.5, 0), (1, 1, BOARD + 2)),
                ((0, 0.5, -BOARD / 2 - 0.5), (BOARD + 2, 1, 1)),
                ((0, 0.5, BOARD / 2 + 0.5), (BOARD + 2, 1, 1))]:
    Entity(model='cube', position=pos, scale=sc, color=WALL_COLOR)

# ------------------------- HUD -------------------------
score_text = Text(text='SCORE 0    BEST 0', position=(-0.87, 0.44),
                  origin=(0, 0), scale=2, color=color.white)
help_text = Text(text='ARROW KEYS / WASD - steer          R - restart',
                 position=(-0.87, -0.45), origin=(0, 0), scale=1.25,
                 color=color.Color(205, 210, 225))
message_text = Text(text='', position=(0, 0.02), origin=(0, 0), scale=2.4,
                    color=color.yellow)

# ------------------------- game state -------------------------
HEAD_COLOR = color.Color(170, 255, 170)
BODY_COLOR = color.Color(56, 186, 92)
FOOD_COLOR = color.Color(232, 62, 62)
DEAD_COLOR = color.Color(190, 72, 72)

snake = []                  # entities, head first
cells = []                  # grid coords (x, z), head first
food = None
food_cell = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
best = 0
step_delay = START_DELAY
move_timer = 0.0
game_over = False
anim = 0.0


def cell_to_world(x, z):
    return Vec3((x - HALF) * CELL, 0.5, (z - HALF) * CELL)


def make_segment(world_pos, is_head=False):
    return Entity(model='cube', scale=0.9 if not is_head else 0.95,
                  color=HEAD_COLOR if is_head else BODY_COLOR,
                  position=world_pos)


def update_score_text():
    score_text.text = 'SCORE %d    BEST %d' % (score, best)


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells]
    if not free:
        food = None
        food_cell = None
        end_game('YOU FILLED THE WHOLE BOARD - YOU WIN!')
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=FOOD_COLOR,
                      position=cell_to_world(*food_cell))
    else:
        food.position = cell_to_world(*food_cell)
    food.rotation_y = 45


def reset_game():
    global snake, cells, direction, pending_direction, score, step_delay
    global move_timer, game_over, food
    for e in snake:
        destroy(e)
    snake = []
    cells = []
    start = GRID // 2
    for i in range(3):                      # head first, body behind it
        x = start - i
        cells.append((x, start))
        snake.append(make_segment(cell_to_world(x, start), is_head=(i == 0)))
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    step_delay = START_DELAY
    move_timer = 0.0
    game_over = False
    message_text.text = ''
    spawn_food()
    update_score_text()


def end_game(reason):
    global game_over, best
    game_over = True
    best = max(best, score)
    for e in snake:
        e.color = DEAD_COLOR
    update_score_text()
    message_text.text = reason + '\n\nPress  R  to play again'


def step():
    global direction, cells, snake, food_cell, score, step_delay
    direction = pending_direction
    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game('CRASHED INTO THE WALL!')
        return

    eating = ((nx, nz) == food_cell)
    body_to_check = cells if eating else cells[:-1]

    # self
    if (nx, nz) in body_to_check:
        end_game('BIT YOURSELF!')
        return

    if snake:
        snake[0].color = BODY_COLOR          # old head becomes body
    cells.insert(0, (nx, nz))
    snake.insert(0, make_segment(cell_to_world(nx, nz), is_head=True))

    if eating:
        score += 1
        step_delay = max(MIN_DELAY, step_delay - SPEED_STEP)
        update_score_text()
        spawn_food()
    else:
        destroy(snake.pop())
        cells.pop()


def handle_key(key):
    global pending_direction
    if key == 'r':
        reset_game()
        return
    if key in ('up arrow', 'w'):
        d = (0, 1)
    elif key in ('down arrow', 's'):
        d = (0, -1)
    elif key in ('left arrow', 'a'):
        d = (-1, 0)
    elif key in ('right arrow', 'd'):
        d = (1, 0)
    else:
        return
    if game_over:
        return
    if (d[0], d[1]) == (-direction[0], -direction[1]):
        return                                # no 180 degree turns
    pending_direction = d


def input(key):
    handle_key(key)


class SnakeController(Entity):
    def on_key_press(self, key, modifiers):
        handle_key(key)


controller = SnakeController()


def update():
    global move_timer, anim
    dt = min(time.dt, 0.05)
    anim += dt

    if food is not None:
        if not game_over:
            food.rotation_y += dt * 120
        food.y = 0.55 + math.sin(anim * 3.0) * 0.12

    if game_over:
        return

    move_timer += dt
    while move_timer >= step_delay:
        move_timer -= step_delay
        if game_over:
            break
        step()


reset_game()
app.run()
