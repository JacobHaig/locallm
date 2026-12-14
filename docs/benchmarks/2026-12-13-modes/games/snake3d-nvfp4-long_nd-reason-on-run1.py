import random
import time
from ursina import *

# ---------------------------------------------------------------- setup
app = Ursina()
window.title = '3D Snake'
window.borderless = False

GRID = 20
FLOOR_COLOR = color.rgb(40, 90, 40)
SNAKE_COLOR = color.rgb(60, 220, 90)
HEAD_COLOR = color.rgb(20, 160, 60)
FOOD_COLOR = color.rgb(230, 60, 60)

# camera looking down at an angle
camera.position = (0, 24, -20)
camera.rotation = (52, 0, 0)

# floor
floor = Entity(model='cube', scale=(GRID + 2, 0.4, GRID + 2),
               y=-0.2, color=FLOOR_COLOR)

# simple border walls for looks
wall_mat = color.rgb(25, 55, 25)
for pos, scl in [((0, 0.25, GRID / 2 + 0.5), (GRID + 2, 0.5, 1)),
                 ((0, 0.25, -GRID / 2 - 0.5), (GRID + 2, 0.5, 1)),
                 ((GRID / 2 + 0.5, 0.25, 0), (1, 0.5, GRID + 2)),
                 ((-GRID / 2 - 0.5, 0.25, 0), (1, 0.5, GRID + 2))]:
    Entity(model='cube', position=pos, scale=scl, color=wall_mat)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                color=color.yellow)

# ---------------------------------------------------------------- helpers
def cell_to_pos(cx, cy):
    """grid cell (0..GRID-1) -> world position of cube centre"""
    return (cx - GRID / 2 + 0.5, 0.5, cy - GRID / 2 + 0.5)

# ---------------------------------------------------------------- game state
snake = []          # list of Entity, head first
snake_cells = []    # list of (cx, cy), head first
direction = (1, 0)
pending_dir = (1, 0)
food = None
score = 0
game_over = False
last_step = 0.0
start_time = time.time()

def base_interval():
    # speed increases gradually with score
    return max(0.07, 0.28 - score * 0.006)

def spawn_food():
    global food
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in snake_cells]
    if not free:
        return  # board full: win state effectively
    food = Entity(model='cube', scale=0.9, position=cell_to_pos(*random.choice(free)),
                  color=FOOD_COLOR)
    food.animation('pulse', duration=0.0, scale=Vector3(0.9, 0.9, 0.9))

def reset_game():
    global snake, snake_cells, direction, pending_dir, food
    global score, game_over, last_step
    for e in snake:
        destroy(e)
    if food:
        destroy(food)
    snake = []
    snake_cells = []
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    game_over = False
    last_step = time.time()
    msg_text.text = ''
    # start in the middle facing right
    start_x, start_y = GRID // 2, GRID // 2
    for i in range(3):
        cx = start_x - i
        h = Entity(model='cube', scale=0.9, position=cell_to_pos(cx, start_y),
                   color=HEAD_COLOR if i == 0 else SNAKE_COLOR)
        snake.append(h)
        snake_cells.append((cx, start_y))
    snake[0].color = HEAD_COLOR
    spawn_food()
    score_text.text = f'Score: {score}'

# ---------------------------------------------------------------- input
def input(key):
    global direction, pending_dir, game_over
    if key == 'escape':
        application.quit()
    if key == 'r' and game_over:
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

# ---------------------------------------------------------------- update
def update():
    global snake, snake_cells, direction, pending_dir
    global food, score, game_over, last_step

    if game_over:
        return

    now = time.time()
    if now - last_step < base_interval():
        return
    last_step = now

    # forbid reversing into yourself
    if (pending_dir[0] != -direction[0] or pending_dir[1] != -direction[1]):
        direction = pending_dir

    hx, hy = snake_cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return

    # self collision (tail cell is fine if we're about to move off it)
    body = snake_cells[:-1] if (nx, ny) != snake_cells[-1] else snake_cells
    if (nx, ny) in body:
        end_game()
        return

    ate = (nx, ny) == (hx + direction[0], hy + direction[1]) and food and \
          tuple(food.position.round(1)) == tuple(round(v, 1) for v in cell_to_pos(nx, ny))

    # new head
    head = Entity(model='cube', scale=0.9, position=cell_to_pos(nx, ny), color=HEAD_COLOR)
    # recolour old head
    if len(snake) > 1:
        snake[0].color = SNAKE_COLOR
    snake.insert(0, head)
    snake_cells.insert(0, (nx, ny))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        food = None
        spawn_food()
        # grow: old tail stays put, so add a tail segment
        tx, ty = snake_cells[-1]
        tail = Entity(model='cube', scale=0.9, position=cell_to_pos(tx, ty), color=SNAKE_COLOR)
        snake.append(tail)
    else:
        # remove tail
        tail = snake.pop()
        destroy(tail)
        snake_cells.pop()

def end_game():
    global game_over
    game_over = True
    msg_text.text = f'GAME OVER - Score: {score}\nPress R to restart'

reset_game()
app.run()
