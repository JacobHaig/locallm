import math
import random

from ursina import *

# ---------- settings ----------
BOARD = 20
CELL = 1.0
START_INTERVAL = 0.15
MIN_INTERVAL = 0.06
SPEED_STEP = 0.008

HEAD_COLOR = (0.25, 1.0, 0.35)
BODY_COLOR = (0.10, 0.70, 0.20)
FOOD_COLOR = (1.0, 0.25, 0.25)

window.title = "3D Snake"
camera.position = (0, 17, 16)
camera.look_at((0, 0, 0))
light(position=(8, 16, 8), color=(1, 1, 1), energy=1)


def cell_pos(cx, cz, y=0):
    return (cx - BOARD // 2, y, cz - BOARD // 2)


# ---------- board ----------
for x in range(BOARD):
    for z in range(BOARD):
        shade = 0.14 if (x + z) % 2 == 0 else 0.10
        cube(
            position=cell_pos(x, z),
            width=CELL * 0.98,
            height=0.25,
            depth=CELL * 0.98,
            color=(shade, shade + 0.06, shade),
        )

# ---------- UI ----------
score_text = Text(
    "Score: 0",
    screen_space=True,
    scale=1.2,
    color=(1, 1, 0.9),
    position=(-3.2, 3.2),
)
over_text = Text(
    "Game Over - press R to restart",
    screen_space=True,
    scale=1.6,
    color=(1, 0.35, 0.35),
    position=(0, 1),
)
over_text.visible = False

# ---------- state ----------
snake = []
snake_entities = []
direction = (1, 0)
direction_queue = []
food = None
food_entity = None
score = 0
tick_interval = START_INTERVAL
game_over = False
last_tick = 0.0


def spawn_food():
    global food, food_entity
    free = [(x, z) for x in range(BOARD) for z in range(BOARD) if (x, z) not in snake]
    if not free:
        food = None
        return
    food = random.choice(free)
    if food_entity:
        food_entity.destroy()
    food_entity = cube(
        position=cell_pos(*food, y=0.35),
        width=0.7,
        height=0.7,
        depth=0.7,
        color=FOOD_COLOR,
        emissive=(0.25, 0.05, 0.05),
    )


def end_game():
    global game_over
    game_over = True
    over_text.visible = True


def tick():
    global score, tick_interval, direction
    if direction_queue:
        direction = direction_queue.pop(0)
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]
    if not (0 <= nx < BOARD and 0 <= nz < BOARD):
        end_game()
        return
    eating = (nx, nz) == food
    body = snake[1:] if eating else snake[1:-1]
    if (nx, nz) in body:
        end_game()
        return
    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        tick_interval = max(MIN_INTERVAL, START_INTERVAL - SPEED_STEP * score)
        spawn_food()
    else:
        snake.pop()
    for i, (cx, cz) in enumerate(snake):
        if i < len(snake_entities):
            snake_entities[i].position = cell_pos(cx, cz, 0.3)
        else:
            snake_entities.append(
                cube(
                    position=cell_pos(cx, cz, 0.3),
                    width=0.8,
                    height=0.8,
                    depth=0.8,
                    color=BODY_COLOR,
                )
            )
    snake_entities[0].color = HEAD_COLOR
    score_text.text = f"Score: {score}"


def restart():
    global score, tick_interval, direction, direction_queue, snake, snake_entities, game_over, last_tick
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    score = 0
    tick_interval = START_INTERVAL
    direction = (1, 0)
    direction_queue = []
    snake = [(10, 10), (9, 10), (8, 10)]
    game_over = False
    for cx, cz in snake:
        snake_entities.append(
            cube(
                position=cell_pos(cx, cz, 0.3),
                width=0.8,
                height=0.8,
                depth=0.8,
                color=BODY_COLOR,
            )
        )
    snake_entities[0].color = HEAD_COLOR
    spawn_food()
    score_text.text = f"Score: {score}"
    over_text.visible = False
    last_tick = time()


def set_direction(nx, nz):
    global direction_queue
    if game_over:
        return
    last = direction_queue[-1] if direction_queue else direction
    if (nx, nz) == (-last[0], -last[1]):
        return
    if direction_queue and direction_queue[-1] == (nx, nz):
        return
    direction_queue.append((nx, nz))


@input.on_press('up')
@input.on_press('w')
def go_up():
    set_direction(0, -1)


@input.on_press('down')
@input.on_press('s')
def go_down():
    set_direction(0, 1)


@input.on_press('left')
@input.on_press('a')
def go_left():
    set_direction(-1, 0)


@input.on_press('right')
@input.on_press('d')
def go_right():
    set_direction(1, 0)


@input.on_press('r')
def restart_on_r():
    if game_over:
        restart()


def update():
    global last_tick
    if not game_over:
        now = time()
        if now - last_tick >= tick_interval:
            last_tick = now
            tick()
        if food_entity:
            food_entity.y = 0.35 + math.sin(time() * 4) * 0.08


restart()
