from ursina import *
import random
import math

GRID = 20                # board is GRID x GRID cells
BASE_INTERVAL = 0.28     # seconds per step at the start
MIN_INTERVAL = 0.09      # fastest allowed step interval
SPEEDUP = 0.012          # interval reduction per food eaten

HEAD_COLOR = Color(0.35, 1.00, 0.45)
BODY_COLOR = Color(0.10, 0.65, 0.25)
FOOD_COLOR = Color(1.00, 0.25, 0.20)
WALL_COLOR = Color(0.35, 0.35, 0.45)
FLOOR_COLOR = Color(0.12, 0.30, 0.12)
GRID_COLOR = Color(0.25, 0.45, 0.25)


def cell_to_world(x, z):
    """Convert grid coordinates to world coordinates."""
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.size = (1280, 800)
window.exit_on_esc = True

# ---------- Board ----------
Entity(model='cube', scale=(GRID, 1, GRID), y=-0.5, color=FLOOR_COLOR)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(p, 0.02, 0), color=GRID_COLOR)
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.02, p), color=GRID_COLOR)

Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=WALL_COLOR)
Entity(model='cube', scale=(1, 1, GRID + 2), position=(GRID / 2 + 0.5, 0.5, 0), color=WALL_COLOR)
Entity(model='cube', scale=(1, 1, GRID + 2), position=(-GRID / 2 - 0.5, 0.5, 0), color=WALL_COLOR)

# ---------- Food ----------
food = Entity(model='cube', color=FOOD_COLOR, position=(0, 0.5, 0))

# ---------- Camera (above, looking down at an angle) ----------
camera.position = (0, 26, 26)
camera.look_at(Vec3(0, 0, 0))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=Color(1, 1, 1))
Text(text='Steer with Arrow Keys or WASD  |  R = restart',
     position=(0, -0.45), origin=(0, 0), scale=1.2, color=Color(0.8, 0.8, 0.8))
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5,
                      color=Color(1, 0.2, 0.2), enabled=False)

# ---------- Game state ----------
snake = []
snake_entities = []
direction = (1, 0)
direction_queue = []
food_cell = (0, 0)
score = 0
interval = BASE_INTERVAL
step_timer = 0.0
game_over = False


def spawn_food():
    global food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        return False
    food_cell = random.choice(free)
    food.position = cell_to_world(*food_cell)
    return True


def reset():
    global snake, snake_entities, direction, direction_queue
    global score, interval, step_timer, game_over
    for e in snake_entities:
        destroy(e)
    snake = [(10, 10), (9, 10), (8, 10)]
    snake_entities = []
    for i, (x, z) in enumerate(snake):
        e = Entity(model='cube', position=cell_to_world(x, z),
                   color=HEAD_COLOR if i == 0 else BODY_COLOR)
        snake_entities.append(e)
    direction = (1, 0)
    direction_queue = []
    score = 0
    interval = BASE_INTERVAL
    step_timer = 0.0
    game_over = False
    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    spawn_food()


def end_game(message):
    global game_over
    game_over = True
    game_over_text.text = message + '\n\nPress R to restart'
    game_over_text.enabled = True
    if snake_entities:
        snake_entities[0].color = Color(1, 0.2, 0.2)


def queue_direction(d):
    last = direction_queue[-1] if direction_queue else direction
    if d == last:
        return
    if d[0] == -last[0] and d[1] == -last[1]:  # no 180-degree turns
        return
    if len(direction_queue) < 2:
        direction_queue.append(d)


def step():
    global direction, score, interval
    if direction_queue:
        direction = direction_queue.pop(0)

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game('GAME OVER')
        return

    eating = (nx == food_cell[0] and nz == food_cell[1])
    body = snake if eating else snake[:-1]
    # self collision (tail cell frees up when not eating)
    if (nx, nz) in body:
        end_game('GAME OVER')
        return

    snake.insert(0, (nx, nz))
    snake_entities.insert(0, Entity(model='cube', position=cell_to_world(nx, nz),
                                    color=HEAD_COLOR))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_INTERVAL, BASE_INTERVAL - score * SPEEDUP)
        if not spawn_food():
            end_game('YOU WIN!')
    else:
        snake.pop()
        destroy(snake_entities.pop())


def update():
    global step_timer
    food.scale = 0.8 + 0.12 * math.sin(time.real_time * 6)
    if game_over:
        return
    step_timer += time.dt
    if step_timer >= interval:
        step_timer = 0.0
        step()


def input(key):
    if key == 'r':
        reset()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        queue_direction((0, -1))
    elif key in ('down arrow', 's'):
        queue_direction((0, 1))
    elif key in ('left arrow', 'a'):
        queue_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        queue_direction((1, 0))


reset()
app.run()
