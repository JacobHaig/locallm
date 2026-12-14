from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

board = Entity(
    model='plane',
    scale=(GRID, 1, GRID),
    texture='white_cube',
    texture_scale=(GRID, GRID),
    color=color.rgb(45, 95, 45),
    position=(GRID / 2 - 0.5, 0, GRID / 2 - 0.5)
)

camera.position = (GRID / 2 - 0.5, 24, -13)
camera.rotation = (55, 0, 0)

score_text = Text(text='Score: 0', position=(0, 0.42, 0), scale=1.4,
                  origin=(0, 0), color=color.white)
msg_text = Text(text='', position=(0, 0, 0), scale=2.2,
                color=color.orange, origin=(0, 0))

SNAKE_CELLS = []      # list of (x, y), head first
SNAKE_ENTS = {}       # (x, y) -> Entity
FOOD = None
DIR = (0, 1)          # grid direction, y maps to z
PENDING = DIR
SCORE = 0
ALIVE = True
STEP_TIME = 0.0
INTERVAL = 0.25


def cell_pos(x, y):
    return (x, 0.5, y)


def make_snake_segment(x, y, is_head=False):
    ent = Entity(model='cube', scale=0.9,
                 color=color.lime if is_head else color.green,
                 position=cell_pos(x, y))
    SNAKE_ENTS[(x, y)] = ent


def spawn_food():
    global FOOD
    occupied = set(SNAKE_CELLS)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        msg_text.text = 'YOU WIN! Press R to restart'
        global ALIVE
        ALIVE = False
        return
    c = random.choice(free)
    if FOOD is None:
        FOOD = Entity(model='cube', scale=0.8, color=color.red, position=cell_pos(*c))
    else:
        FOOD.position = cell_pos(*c)


def reset_game():
    global SNAKE_CELLS, SNAKE_ENTS, FOOD, DIR, PENDING, SCORE, ALIVE, STEP_TIME, INTERVAL
    for ent in SNAKE_ENTS.values():
        destroy(ent)
    if FOOD is not None:
        destroy(FOOD)
    SNAKE_CELLS = []
    SNAKE_ENTS = {}
    FOOD = None
    DIR = (0, 1)
    PENDING = DIR
    SCORE = 0
    ALIVE = True
    STEP_TIME = 0.0
    INTERVAL = 0.25
    score_text.text = 'Score: 0'
    msg_text.text = ''
    start = GRID // 2
    for i, x in enumerate(range(start, start - 3, -1)):
        SNAKE_CELLS.append((x, start))
        make_snake_segment(x, start, is_head=(i == 0))
    spawn_food()


def game_over():
    global ALIVE
    ALIVE = False
    msg_text.text = 'Game Over! Press R to restart'


def step():
    global DIR, PENDING, SCORE, INTERVAL, ALIVE
    DIR = PENDING
    hx, hy = SNAKE_CELLS[0]
    head = (hx + DIR[0], hy + DIR[1])
    nx, ny = head

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        game_over()
        return

    # self collision (tail cell will move away unless we grow, so exclude last segment)
    body = SNAKE_CELLS[:-1] if len(SNAKE_CELLS) > 1 else []
    if head in body:
        game_over()
        return

    # move head
    SNAKE_CELLS.insert(0, head)
    make_snake_segment(nx, ny, is_head=True)

    if head == (round(FOOD.x), round(FOOD.z)):
        SCORE += 1
        score_text.text = f'Score: {SCORE}'
        INTERVAL = max(0.07, 0.25 - SCORE * 0.01)
        spawn_food()
    else:
        tail = SNAKE_CELLS.pop()
        ent = SNAKE_ENTS.pop(tail, None)
        if ent:
            destroy(ent)

    # recolor head
    if len(SNAKE_CELLS) > 1:
        old_head = SNAKE_ENTS.get(SNAKE_CELLS[1])
        if old_head:
            old_head.color = color.green


def input(key):
    mapping = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        d = mapping[key]
        # ignore direct reversal
        if ALIVE and (d[0] != -DIR[0] or d[1] != -DIR[1]):
            global PENDING
            PENDING = d
    if key == 'r':
        reset_game()


def update():
    global STEP_TIME
    if not ALIVE:
        return
    STEP_TIME += time.dt
    if STEP_TIME >= INTERVAL:
        STEP_TIME = 0.0
        step()


reset_game()
app.run()
