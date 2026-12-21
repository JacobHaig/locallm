from ursina import *
import random
import math

# ------------------------------------------------------------------ config
GRID        = 20
CELL        = 1.0
BOARD       = GRID * CELL
HALF        = BOARD / 2
START_DELAY = 0.22          # seconds per step at the beginning
MIN_DELAY   = 0.075         # fastest allowed step
SPEEDUP     = 0.006         # delay removed per apple

HEAD_COLOR = color.rgb(140, 255, 120)
BODY_COLOR = color.rgb(35, 190, 115)
FOOD_COLOR = color.rgb(255, 70, 60)

# ------------------------------------------------------------------ app
app = Ursina()
window.title = '3D Snake  (Ursina)'
camera.background_color = color.rgb(14, 16, 28)
if hasattr(window, 'exit_button') and window.exit_button:
    window.exit_button.visible = False
if hasattr(window, 'fps_counter') and window.fps_counter:
    window.fps_counter.enabled = False

# camera looking down at the board from an angle
camera.position = (0, 22, -21)
camera.look_at(Vec3(0, 0, 0))

# ------------------------------------------------------------------ board
Entity(model='cube', scale=(BOARD, 0.4, BOARD), y=-0.2, color=color.rgb(28, 72, 46))

for i in range(GRID + 1):
    p = -HALF + i * CELL
    Entity(model='cube', position=(p, 0.02, 0), scale=(0.035, 0.02, BOARD),
           color=color.rgb(90, 165, 120))
    Entity(model='cube', position=(0, 0.02, p), scale=(BOARD, 0.02, 0.035),
           color=color.rgb(90, 165, 120))

WALL_H, WALL_T = 0.9, 0.4
Entity(model='cube', position=(0, WALL_H / 2, -HALF - WALL_T / 2),
       scale=(BOARD + 2 * WALL_T, WALL_H, WALL_T), color=color.rgb(62, 64, 82))
Entity(model='cube', position=(0, WALL_H / 2, HALF + WALL_T / 2),
       scale=(BOARD + 2 * WALL_T, WALL_H, WALL_T), color=color.rgb(62, 64, 82))
Entity(model='cube', position=(-HALF - WALL_T / 2, WALL_H / 2, 0),
       scale=(WALL_T, WALL_H, BOARD), color=color.rgb(50, 52, 68))
Entity(model='cube', position=(HALF + WALL_T / 2, WALL_H / 2, 0),
       scale=(WALL_T, WALL_H, BOARD), color=color.rgb(50, 52, 68))

# ------------------------------------------------------------------ ui
score_text = Text(text='Score: 0', position=(-0.78, 0.45), scale=1.3,
                  color=color.white, parent=camera.ui)
length_text = Text(text='Length: 3', position=(-0.78, 0.38), scale=1.0,
                   color=color.gray(0.85), parent=camera.ui)
help_text = Text(text='Arrows / WASD to steer     R = restart     ESC = quit',
                 position=(0, -0.44), origin=(0, 0), scale=1.0,
                 color=color.gray(0.8), parent=camera.ui)
game_over_text = Text(text='', origin=(0, 0), scale=2, color=color.orange,
                      parent=camera.ui)
game_over_text.enabled = False

# ------------------------------------------------------------------ state
segments    = []          # list of Entity (index 0 = head)
snake       = []          # list of (i, j) grid cells, head first
turn_queue  = []
direction   = (1, 0)
score       = 0
step_delay  = START_DELAY
timer       = 0.0
elapsed     = 0.0
game_over   = False
food        = None
food_cell   = None


def cell_position(i, j, y=0.5):
    return Vec3((i - (GRID - 1) / 2) * CELL, y, (j - (GRID - 1) / 2) * CELL)


def build_snake():
    global snake
    for s in segments:
        destroy(s)
    segments.clear()
    snake.clear()
    mid = GRID // 2
    snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
    for idx, (i, j) in enumerate(snake):
        segments.append(Entity(model='cube', scale=0.88,
                               position=cell_position(i, j),
                               color=HEAD_COLOR if idx == 0 else BODY_COLOR))


def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    if not free:
        end_game('YOU WIN!')
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=FOOD_COLOR,
                      position=cell_position(food_cell[0], food_cell[1], 0.6))
    else:
        food.position = cell_position(food_cell[0], food_cell[1], 0.6)


def end_game(message='GAME OVER'):
    global game_over
    if game_over:
        return
    game_over = True
    game_over_text.text = '%s\n\nFinal Score: %d\n\nPress  R  to play again' % (message, score)
    game_over_text.enabled = True


def new_game():
    global direction, turn_queue, score, step_delay, timer, game_over, food
    for s in segments:
        destroy(s)
    segments.clear()
    snake.clear()
    if food is not None:
        destroy(food)
        food = None
    direction = (1, 0)
    turn_queue = []
    score = 0
    step_delay = START_DELAY
    timer = 0.0
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    length_text.text = 'Length: %d' % len(snake)
    build_snake()
    length_text.text = 'Length: %d' % len(snake)
    spawn_food()


def queue_turn(d):
    last = turn_queue[-1] if turn_queue else direction
    if d == last:
        return
    if d[0] == -last[0] and d[1] == -last[1]:
        return                      # no reversing into yourself
    if len(turn_queue) < 2:
        turn_queue.append(d)


def step():
    global direction, score, step_delay
    if turn_queue:
        direction = turn_queue.pop(0)

    hi, hj = snake[0]
    ni, nj = hi + direction[0], hj + direction[1]
    eats = ((ni, nj) == food_cell)
    body = snake if eats else snake[:-1]

    if not (0 <= ni < GRID and 0 <= nj < GRID) or (ni, nj) in body:
        end_game('GAME OVER')
        return

    segments.insert(0, Entity(model='cube', scale=0.9, color=HEAD_COLOR,
                              position=cell_position(ni, nj)))
    snake.insert(0, (ni, nj))

    if eats:
        if len(segments) > 1:
            segments[1].color = BODY_COLOR
        score += 1
        step_delay = max(MIN_DELAY, START_DELAY - score * SPEEDUP)
        score_text.text = 'Score: %d' % score
        spawn_food()
    else:
        destroy(segments.pop())
        snake.pop()

    length_text.text = 'Length: %d' % len(snake)


# ------------------------------------------------------------------ input
def input(key):
    if key == 'escape':
        application.quit()
        return
    if key == 'r':
        new_game()
        return
    if game_over:
        return

    if key in ('up arrow', 'w', 'z'):
        queue_turn((0, 1))
    elif key in ('down arrow', 's'):
        queue_turn((0, -1))
    elif key in ('left arrow', 'a', 'q'):
        queue_turn((-1, 0))
    elif key in ('right arrow', 'd'):
        queue_turn((1, 0))


# ------------------------------------------------------------------ loop
def update():
    global timer, elapsed
    elapsed += time.deltaTime

    if food is not None:
        food.rotation_y += 110 * time.deltaTime
        food.y = 0.6 + math.sin(elapsed * 4.0) * 0.13

    if game_over:
        return

    timer += time.deltaTime
    while timer >= step_delay:
        timer -= step_delay
        step()
        if game_over:
            break


new_game()
app.run()
