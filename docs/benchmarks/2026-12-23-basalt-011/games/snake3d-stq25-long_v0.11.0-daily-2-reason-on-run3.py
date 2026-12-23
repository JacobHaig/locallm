from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- Board ----------------
board = Entity(model='plane', texture=None, color=color.rgb(35, 60, 35), scale=(GRID, 1, GRID))
for i in range(GRID + 1):
    v = i - GRID / 2
    Entity(model='plane', scale=(0.05, 1, GRID), position=(v, 0.02, 0), color=color.gray)
    Entity(model='plane', scale=(GRID, 1, 0.05), position=(0, 0.02, v), color=color.gray)

# ---------------- Camera ----------------
camera.position = (0, 26, -26)
camera.rotation = (52, 0, 0)

# ---------------- UI ----------------
score_text = Text(text='', position=(-0.85, 0.45), scale=1.4, color=color.white, parent=camera.ui)
message_text = Text(text='', position=(0, 0), scale=2, color=color.white, parent=camera.ui)

# ---------------- Helpers ----------------
def cell_pos(cell):
    return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

# ---------------- Game state ----------------
snake = []
segments = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food = None
score = 0
move_timer = 0.0
move_interval = 0.22
game_over = False


def make_segment(cell, is_head=False):
    e = Entity(model='cube', scale=0.9, position=cell_pos(cell),
               color=color.green if is_head else color.lime)
    segments.append(e)
    return e


def spawn_food():
    global food_pos, food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        end_game('YOU WIN!')
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.9, position=cell_pos(food_pos), color=color.red)


def update_score():
    score_text.text = f'Score: {score}'


def end_game(msg):
    global game_over
    game_over = True
    message_text.text = f'{msg}  -  press R to restart'


def restart():
    global snake, direction, next_direction, score, move_timer, move_interval
    global game_over, food_pos, food
    for e in segments:
        destroy(e)
    segments.clear()
    if food:
        destroy(food)
    food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    for i, c in enumerate(snake):
        make_segment(c, is_head=(i == 0))
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_timer = 0.0
    move_interval = 0.22
    game_over = False
    message_text.text = ''
    spawn_food()
    update_score()


def set_dir(dx, dz):
    global next_direction
    next_direction = (dx, dz)


def step():
    global direction, food_pos, score, move_interval
    if (next_direction[0] + direction[0], next_direction[1] + direction[1]) != (0, 0):
        direction = next_direction
    head = snake[0]
    new = (head[0] + direction[0], head[1] + direction[1])
    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID) or new in snake:
        end_game('GAME OVER')
        return
    if segments:
        segments[-1].color = color.lime  # previous head becomes body
    snake.insert(0, new)
    make_segment(new, is_head=True)
    if new == food_pos:
        score += 1
        update_score()
        move_interval = max(0.08, move_interval - 0.006)  # speed up gradually
        destroy(food)
        food = None
        spawn_food()
    else:
        snake.pop()
        destroy(segments.pop())


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()


def input(key):
    if key == 'r':
        restart()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        set_dir(0, 1)
    elif key in ('down arrow', 's'):
        set_dir(0, -1)
    elif key in ('left arrow', 'a'):
        set_dir(-1, 0)
    elif key in ('right arrow', 'd'):
        set_dir(1, 0)


restart()
app.run()
