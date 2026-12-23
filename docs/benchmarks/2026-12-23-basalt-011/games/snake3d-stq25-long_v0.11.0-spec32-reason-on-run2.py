from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.22   # seconds per step at score 0
MIN_INTERVAL = 0.08    # fastest step interval
SPEEDUP = 0.006        # interval reduction per food eaten

app = Ursina()
window.title = '3D Snake'
window.color = color.gray.dark
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 17, -13)
camera.rotation = (48, 0, 0)

# board
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.color(0, 0, 0.25))

def make_wall(x, z, sx, sz):
    Entity(model='cube', position=(x, 0.3, z), scale=(sx, 0.6, sz), color=color.maroon)

make_wall(0, -(GRID / 2 + 0.5), GRID + 2, 1)
make_wall(0,  (GRID / 2 + 0.5), GRID + 2, 1)
make_wall(-(GRID / 2 + 0.5), 0, 1, GRID + 2)
make_wall( (GRID / 2 + 0.5), 0, 1, GRID + 2)

food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.gold)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.35), scale=2, color=color.red)
game_over_text.enabled = False

snake = []          # list of (x, z), head first
segments = []       # parallel list of cube entities, head first
direction = (1, 0)
pending = None
food_pos = (0, 0)
score = 0
interval = BASE_INTERVAL
game_over = False
timer = 0.0
clock = 0.0


def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def spawn_food():
    global food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        return  # board full, player wins by surviving
    food_pos = random.choice(free)
    food.position = cell_pos(*food_pos)


def reset_game():
    global snake, segments, direction, pending, score, interval
    global game_over, timer, food_pos

    for e in segments:
        destroy(e)
    segments = []

    cx, cz = GRID // 2, GRID // 2
    snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
    for i, cell in enumerate(snake):
        col = color.green.light if i == 0 else color.green.dark
        segments.append(Entity(model='cube', scale=(0.95, 0.95, 0.95),
                               color=col, position=cell_pos(*cell)))

    direction = (1, 0)
    pending = None
    score = 0
    interval = BASE_INTERVAL
    game_over = False
    timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def die():
    global game_over
    game_over = True
    game_over_text.enabled = True


def step():
    global direction, pending, score, interval

    if pending is not None:
        if not (pending[0] == -direction[0] and pending[1] == -direction[1]):
            direction = pending
    pending = None

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        return die()

    eating = (nx, nz) == food_pos
    body = snake if eating else snake[:-1]

    # self collision
    if (nx, nz) in body:
        return die()

    head = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                  color=color.green.light, position=cell_pos(nx, nz))
    segments.insert(0, head)
    if len(segments) > 1:
        segments[1].color = color.green.dark
    snake.insert(0, (nx, nz))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_INTERVAL, BASE_INTERVAL - score * SPEEDUP)
        spawn_food()
    else:
        snake.pop()
        destroy(segments.pop())


def input(key):
    global pending, game_over

    if game_over:
        if key == 'r':
            reset_game()
        return

    if key in ('up arrow', 'w'):
        pending = (0, 1)
    elif key in ('down arrow', 's'):
        pending = (0, -1)
    elif key in ('left arrow', 'a'):
        pending = (-1, 0)
    elif key in ('right arrow', 'd'):
        pending = (1, 0)


def update():
    global timer, clock

    clock += time.dt

    if not game_over:
        timer += time.dt
        if timer >= interval:
            timer = 0.0
            step()

    # decorative food animation
    food.rotation_y += time.dt * 120
    food.y = 0.55 + sin(clock * 3.0) * 0.15


reset_game()
app.run()
