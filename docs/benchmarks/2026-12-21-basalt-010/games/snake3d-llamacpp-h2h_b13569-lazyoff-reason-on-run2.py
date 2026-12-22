from ursina import *
import random

GRID = 20
BASE_STEP = 0.22      # seconds per move at start
MIN_STEP = 0.08       # fastest allowed step time
STEP_DECREASE = 0.008 # speedup per food eaten

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)
scene.background.color = color.rgb(25, 25, 35)

# --- camera looking down at an angle ---
camera.position = (0, 22, -19)
camera.rotation_x = 50
camera.fov = 60

# --- board ---
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.11,
               color=color.rgb(55, 105, 55))
for k in range(GRID + 1):
    p = -GRID / 2 + k
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(p, 0.0, 0),
           color=color.rgb(40, 80, 40))
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.0, p),
           color=color.rgb(40, 80, 40))
wall_color = color.rgb(100, 100, 115)
Entity(model='cube', scale=(GRID + 0.4, 0.5, 0.2), y=0.15, z=-GRID/2 - 0.1, color=wall_color)
Entity(model='cube', scale=(GRID + 0.4, 0.5, 0.2), y=0.15, z= GRID/2 + 0.1, color=wall_color)
Entity(model='cube', scale=(0.2, 0.5, GRID + 0.4), y=0.15, x=-GRID/2 - 0.1, color=wall_color)
Entity(model='cube', scale=(0.2, 0.5, GRID + 0.4), y=0.15, x= GRID/2 + 0.1, color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white)
info_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.4, -0.45), scale=1.0, color=color.gray)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      y=0.3, scale=2.5, color=color.red, enabled=False)

# --- game state ---
snake = []
seg_entities = []
direction = (1, 0)
pending_dir = (1, 0)
score = 0
step_timer = 0.0
game_over = False
food_pos = None
food = Entity(model='cube', scale=0.7, color=color.red)


def cell_pos(i, j):
    return Vec3(i - GRID / 2 + 0.5, 0.45, j - GRID / 2 + 0.5)


def spawn_food():
    global food_pos
    occupied = set(snake)
    free = [(i, j) for i in range(GRID) for j in range(GRID)
            if (i, j) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    food.position = cell_pos(*food_pos)


def make_segment():
    return Entity(model='cube', scale=0.9, color=color.green)


def new_game():
    global snake, seg_entities, direction, pending_dir, score, step_timer, game_over
    for e in seg_entities:
        destroy(e)
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    seg_entities = [make_segment() for _ in snake]
    for idx, cell in enumerate(snake):
        seg_entities[idx].position = cell_pos(*cell)
    seg_entities[0].color = color.lime
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    step_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True


def step():
    global direction, pending_dir, score

    if not (pending_dir[0] == -direction[0] and pending_dir[1] == -direction[1]):
        direction = pending_dir

    hi, hj = snake[0]
    ni, nj = hi + direction[0], hj + direction[1]

    if not (0 <= ni < GRID and 0 <= nj < GRID):
        end_game()
        return

    eating = ((ni, nj) == food_pos)
    body = snake if eating else snake[:-1]
    if (ni, nj) in body:
        end_game()
        return

    snake.insert(0, (ni, nj))
    if eating:
        score += 1
        spawn_food()
        if game_over:
            return
    else:
        destroy(seg_entities.pop())

    while len(seg_entities) < len(snake):
        seg_entities.append(make_segment())
    for idx, cell in enumerate(snake):
        seg_entities[idx].position = cell_pos(*cell)
    seg_entities[0].color = color.lime


def update():
    global step_timer
    if game_over:
        return
    score_text.text = f'Score: {score}'
    step_time = max(MIN_STEP, BASE_STEP - score * STEP_DECREASE)
    step_timer += time.dt
    while step_timer >= step_time:
        step_timer -= step_time
        step()
        if game_over:
            break


def input(key):
    global pending_dir
    if key == 'r':
        new_game()
        return
    d = None
    if key in ('up arrow', 'w'):
        d = (0, 1)
    elif key in ('down arrow', 's'):
        d = (0, -1)
    elif key in ('left arrow', 'a'):
        d = (-1, 0)
    elif key in ('right arrow', 'd'):
        d = (1, 0)
    if d and not (d[0] == -direction[0] and d[1] == -direction[1]):
        pending_dir = d


new_game()
app.run()
