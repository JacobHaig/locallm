from ursina import *
import random

# ---------------------------------------------------------------- config
GRID = 20
START_INTERVAL = 0.25          # seconds per step at score 0
MIN_INTERVAL = 0.07            # fastest allowed step time

HEAD_COLOR = color.lime
BODY_COLOR = color.green
FOOD_COLOR = color.red

# ---------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
window.color = color.gray
window.exit_button.visible = False
window.fps_counter.enabled = False

camera = Camera(position=(0, 22, -17), rotation=(52, 0, 0))

# board
board = Cube(model='plane', scale=(GRID, 1, GRID),
             color=color.Color(0, 0, 0.85), double_sided=True)

# border walls
wall_color = color.Color(0, 0, 0.35)
Cube(position=(0, 0.5,  GRID / 2 + 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Cube(position=(0, 0.5, -GRID / 2 - 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Cube(position=( GRID / 2 + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)
Cube(position=(-GRID / 2 - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.42), scale=1.6,
                  color=color.white)
gameover_text = Text(text='GAME OVER\npress R to restart', origin=(0, 0),
                     position=(0, 0), scale=2.2, color=color.red)
gameover_text.enabled = False

# ---------------------------------------------------------------- helpers
def cell_pos(c, r):
    return Vec3(c - (GRID - 1) / 2, 0.5, r - (GRID - 1) / 2)

# ---------------------------------------------------------------- state
snake = []
snake_parts = []
direction = (1, 0)
pending_dir = (1, 0)
food_pos = (0, 0)
food_cube = Cube(scale=(0.9, 0.9, 0.9), color=FOOD_COLOR)
score = 0
alive = True
move_timer = 0.0


def spawn_food():
    free = [(c, r) for c in range(GRID) for r in range(GRID)
            if (c, r) not in snake]
    if not free:
        game_over()
        return
    food_pos = random.choice(free)
    food_cube.position = cell_pos(*food_pos)


def new_snake():
    global snake, snake_parts, direction, pending_dir, score, alive, move_timer
    for p in snake_parts:
        destroy(p)
    snake_parts = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    alive = True
    move_timer = 0.0
    score_text.text = 'Score: 0'
    gameover_text.enabled = False
    for (c, r) in snake:
        part = Cube(position=cell_pos(c, r), color=BODY_COLOR,
                    scale=(0.9, 0.9, 0.9))
        snake_parts.append(part)
    snake_parts[0].color = HEAD_COLOR
    spawn_food()


def game_over():
    global alive
    alive = False
    gameover_text.enabled = True


def read_input():
    global pending_dir
    candidate = None
    if held_keys['w'] or held_keys['up']:
        candidate = (0, 1)
    elif held_keys['s'] or held_keys['down']:
        candidate = (0, -1)
    elif held_keys['a'] or held_keys['left']:
        candidate = (-1, 0)
    elif held_keys['d'] or held_keys['right']:
        candidate = (1, 0)
    if candidate is None:
        return
    # forbid 180-degree turn
    if (candidate[0] == -direction[0] and candidate[1] == -direction[1]):
        return
    pending_dir = candidate


def step():
    global direction, score, food_pos
    direction = pending_dir
    c, r = snake[0]
    nc, nr = c + direction[0], r + direction[1]

    # wall collision
    if nc < 0 or nc >= GRID or nr < 0 or nr >= GRID:
        game_over()
        return
    # self collision
    if (nc, nr) in snake:
        game_over()
        return

    snake.insert(0, (nc, nr))
    if (nc, nr) == food_pos:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        spawn_food()
        snake_parts.append(Cube(position=(0, -10, 0), color=BODY_COLOR,
                                scale=(0.9, 0.9, 0.9)))
    else:
        snake.pop()

    # reposition all parts to match the snake
    for part, (pc, pr) in zip(snake_parts, snake):
        part.position = cell_pos(pc, pr)
    snake_parts[0].color = HEAD_COLOR


def update():
    global move_timer
    if held_keys['r'] and not alive:
        new_snake()
        return
    if not alive:
        return
    read_input()
    interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.008)
    move_timer += time.dt
    if move_timer >= interval:
        move_timer = 0.0
        step()


new_snake()
app.run()
