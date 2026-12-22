from ursina import *
import random

GRID = 20
BASE_SPEED = 0.18
MIN_SPEED = 0.06
SPEED_STEP = 0.006

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

camera.position = (0, 24, 18)
camera.rotation = (55, 0, 0)

# Board
board = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.dark_gray, y=0)

# Walls
wall_mat = color.rgb(80, 80, 120)
walls = [
    Entity(model='cube', scale=(GRID + 2, 1, 1), pos=(0, 0.5, GRID / 2 + 0.5), color=wall_mat),
    Entity(model='cube', scale=(GRID + 2, 1, 1), pos=(0, 0.5, -GRID / 2 - 0.5), color=wall_mat),
    Entity(model='cube', scale=(1, 1, GRID), pos=(GRID / 2 + 0.5, 0.5, 0), color=wall_mat),
    Entity(model='cube', scale=(1, 1, GRID), pos=(-GRID / 2 - 0.5, 0.5, 0), color=wall_mat),
]

score_text = Text(text='Score: 0', position=(0, 0.42, 0), origin=(0, 0),
                  scale=1.4, color=color.white)
game_over_text = Text(text='', position=(0, 0.5, 0), origin=(0, 0),
                      scale=2, color=color.red)

def grid_pos(x, z):
    off = (GRID - 1) / 2
    return Vec3(x - off, 0.5, z - off)

snake = []
pos_list = []
food = None
food_pos = None
direction = (1, 0)
pending_dir = (1, 0)
score = 0
speed = BASE_SPEED
game_over = False
tick_invoke = None

def add_segment(x, z, is_head=False):
    seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                 position=grid_pos(x, z),
                 color=color.lime if is_head else color.green)
    snake.append(seg)
    pos_list.append((x, z))
    return seg

def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in pos_list]
    if not free:
        game_over_fn()
        return
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                  position=grid_pos(food_pos[0], food_pos[1]),
                  color=color.red)

def game_over_fn():
    global game_over, tick_invoke
    if game_over:
        return
    game_over = True
    if tick_invoke:
        clear_inverse()
        tick_invoke = None
    for seg in snake:
        seg.color = color.rgb(150, 40, 40)
    if food:
        food.color = color.rgb(150, 40, 40)
    game_over_text.text = 'GAME OVER\nPress R to restart'

def schedule_tick():
    global tick_invoke
    if tick_invoke:
        invoke.debounce('snake_tick')
    tick_invoke = invoke(tick, speed, repeats=-1, name='snake_tick')

def tick():
    global direction, pending_dir, score, speed, game_over
    # apply steering (no 180-degree turns)
    if (pending_dir[0] != -direction[0] or pending_dir[1] != -direction[1]) \
            and (pending_dir[0], pending_dir[1]) != (direction[0], direction[1]):
        direction = pending_dir

    hx, hz = pos_list[-1]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over_fn()
        return

    # self collision (tail cell will move away unless growing)
    eating = (nx == food_pos[0] and nz == food_pos[1])
    body_to_check = pos_list if eating else pos_list[:-1]
    if (nx, nz) in body_to_check:
        game_over_fn()
        return

    # new head
    head = add_segment(nx, nz, is_head=True)
    head.color = color.lime
    if len(snake) > 1:
        snake[-2].color = color.green

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        speed = max(MIN_SPEED, speed - SPEED_STEP)
        spawn_food()
        schedule_tick()  # reschedule with new speed
    else:
        old = snake.pop(0)
        pos_list.pop(0)
        destroy(old)

def reset_game():
    global snake, pos_list, direction, pending_dir, score, speed, game_over
    global food, food_pos, tick_invoke
    if tick_invoke:
        invoke.debounce('snake_tick')
        tick_invoke = None
    for seg in snake:
        destroy(seg)
    if food:
        destroy(food)
    snake = []
    pos_list = []
    food = None
    food_pos = None
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    speed = BASE_SPEED
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    cx, cz = GRID // 2, GRID // 2
    for i in range(3):
        add_segment(cx - i, cz, is_head=(i == 0))
    spawn_food()
    schedule_tick()

def key_down(key):
    global pending_dir, game_over
    if game_over:
        if key == 'r':
            reset_game()
        return
    keymap = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in keymap:
        pending_dir = keymap[key]

reset_game()
app.run()
