from ursina import *
import random
import math

# ---------------------------------------------------------------
# 3D Snake - single file, Ursina engine
# ---------------------------------------------------------------

GRID = 20
HALF = (GRID - 1) / 2
START_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_STEP = 0.006

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(12, 16, 26)
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle at the board
camera.position = (0, 26, -26)
camera.rotation = (45, 0, 0)

DirectionalLight(rotation=(35, -25, 0))
AmbientLight(color=color.gray.darken(0.4))


def to_world(x, z):
    """Grid cell -> world position (center of the cube)."""
    return Vec3(x - HALF, 0.5, z - HALF)


# ---------------------------------------------------------------
# Board, checkerboard tiles and walls
# ---------------------------------------------------------------
Entity(model='cube', scale=(GRID + 2, 1, GRID + 2),
       position=(0, -0.55, 0), color=color.gray.darken(0.85))

for x in range(GRID):
    for z in range(GRID):
        shade = 0.6 if (x + z) % 2 == 0 else 0.7
        Entity(model='cube', scale=(1, 0.1, 1),
               position=(x - HALF, -0.05, z - HALF),
               color=color.green.darken(shade))

wall_color = color.gray.darken(0.5)
Entity(model='cube', scale=(GRID + 2, 1.4, 1), position=(0, 0.1, -HALF - 1), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1.4, 1), position=(0, 0.1, HALF + 1), color=wall_color)
Entity(model='cube', scale=(1, 1.4, GRID + 2), position=(-HALF - 1, 0.1, 0), color=wall_color)
Entity(model='cube', scale=(1, 1.4, GRID + 2), position=(HALF + 1, 0.1, 0), color=wall_color)

# ---------------------------------------------------------------
# UI
# ---------------------------------------------------------------
score_text = Text(text='Score: 0', position=(-0.45, 0.45), scale=1.5, color=color.white)
hint_text = Text(text='Steer: Arrow Keys / WASD   |   Restart: R',
                 position=(-0.48, -0.46), scale=1.0, color=color.gray.darken(0.2))
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      position=(0, 0), anchors=(0.5, 0.5),
                      scale=2.2, color=color.red, enabled=False)

# ---------------------------------------------------------------
# Game state
# ---------------------------------------------------------------
HEAD_COLOR = color.green
BODY_COLOR = color.green.darken(0.25)

snake = []
snake_entities = []
food_entity = Entity(model='cube', scale=0.8, color=color.red)

direction = (1, 0)
pending = []
food = (0, 0)
score = 0
move_interval = START_SPEED
move_timer = 0.0
game_over = False


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake]
    if not free:
        score_text.text = 'YOU WIN!'
        end_game()
        return
    food = random.choice(free)
    food_entity.position = Vec3(food[0] - HALF, 0.6, food[1] - HALF)


def add_segment(x, z, is_head=False):
    e = Entity(model='cube', scale=0.9,
               position=to_world(x, z) + Vec3(0, 0.05, 0),
               color=HEAD_COLOR if is_head else BODY_COLOR)
    snake_entities.append(e)


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True


def step():
    global direction, pending, snake, score, move_interval

    # apply a queued turn
    while pending:
        d = pending.pop(0)
        if d != direction and d != (-direction[0], -direction[1]):
            direction = d
            break

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    eats = (nx, nz) == food
    body = snake if eats else snake[:-1]

    # self collision
    if (nx, nz) in body:
        end_game()
        return

    snake.insert(0, (nx, nz))

    if eats:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_SPEED, move_interval - SPEED_STEP)
        add_segment(snake[-1][0], snake[-1][1])  # grow
        spawn_food()
    else:
        snake.pop()

    # move the visuals
    for e, (x, z) in zip(snake_entities, snake):
        e.position = to_world(x, z) + Vec3(0, 0.05, 0)


def restart():
    global snake, snake_entities, direction, pending
    global score, move_interval, move_timer, game_over

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    snake = [(10, 10), (9, 10), (8, 10)]
    for i, (x, z) in enumerate(snake):
        add_segment(x, z, is_head=(i == 0))

    direction = (1, 0)
    pending = []
    score = 0
    move_interval = START_SPEED
    move_timer = 0.0
    game_over = False

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


# ---------------------------------------------------------------
# Input
# ---------------------------------------------------------------
def queue_turn(d):
    last = pending[-1] if pending else direction
    if d == last or d == (-last[0], -last[1]):
        return
    if len(pending) < 2:
        pending.append(d)


def turn_up():    queue_turn((0, 1))
def turn_down():  queue_turn((0, -1))
def turn_left():  queue_turn((-1, 0))
def turn_right(): queue_turn((1, 0))

input('up arrow', turn_up)
input('down arrow', turn_down)
input('left arrow', turn_left)
input('right arrow', turn_right)
input('w', turn_up)
input('s', turn_down)
input('a', turn_left)
input('d', turn_right)
input('r', restart)


# ---------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------
def update():
    global move_timer

    # food animation
    food_entity.rotation_y += time.dt * 120
    food_entity.y = 0.6 + math.sin(time.time() * 4) * 0.15

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        step()


restart()
app.run()
