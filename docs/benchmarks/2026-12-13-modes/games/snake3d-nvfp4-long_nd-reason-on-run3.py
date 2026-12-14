from ursina import *
import random

# ------------------------------------------------------------------ #
#  configuration
# ------------------------------------------------------------------ #
GRID = 20                 # 20 x 20 cells
START_DELAY = 0.19        # seconds per snake step at the beginning
MIN_DELAY = 0.055         # fastest step allowed
SPEED_STEP = 0.0055       # how much faster each apple makes the snake

HEAD_COLOR = color.rgb(150, 255, 150)
BODY_COLOR = color.rgb(35, 190, 95)
FOOD_COLOR = color.rgb(255, 70, 70)

# ------------------------------------------------------------------ #
#  application / window
# ------------------------------------------------------------------ #
app = Ursina()
window.title = '3D Snake'
window.borderless = False
window.exit_button.visible = False
window.fps_counter.visible = False

# ------------------------------------------------------------------ #
#  helpers
# ------------------------------------------------------------------ #
def cell_pos(gx, gy):
    """grid cell (0 .. GRID-1) -> world position of the cube centre"""
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


def make_segment(cell, is_head=False):
    return Entity(model='cube',
                  scale=0.92 if is_head else 0.86,
                  position=cell_pos(*cell),
                  color=HEAD_COLOR if is_head else BODY_COLOR)


# ------------------------------------------------------------------ #
#  board
# ------------------------------------------------------------------ #
Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.2,
       color=color.rgb(24, 62, 38))                      # grass floor

for i in range(GRID + 1):                                # grid lines
    o = i - GRID / 2
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.01, o),
           color=color.rgb(60, 118, 80))
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(o, 0.01, 0),
           color=color.rgb(60, 118, 80))

for sx, sz, px, pz in ((GRID + 2, 0.8, 0, -(GRID / 2 + 0.4)),
                       (GRID + 2, 0.8, 0,  (GRID / 2 + 0.4)),
                       (0.8, GRID + 2, -(GRID / 2 + 0.4), 0),
                       (0.8, GRID + 2,  (GRID / 2 + 0.4), 0)):
    Entity(model='cube', scale=(sx, 0.8, sz), position=(px, 0.4, pz),
           color=color.rgb(120, 78, 46))                 # border walls

# ------------------------------------------------------------------ #
#  camera
# ------------------------------------------------------------------ #
camera.position = (0, 23, -23)
camera.rotation = (45, 0, 0)
camera.fov = 60
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    pass

# ------------------------------------------------------------------ #
#  user interface
# ------------------------------------------------------------------ #
score_text = Text(text='', position=(-0.87, 0.44), scale=2.2, color=color.white)
speed_text = Text(text='', position=(-0.87, 0.36), scale=1.6,
                  color=color.rgb(190, 230, 190))
hint_text = Text(text='Arrows / WASD  steer      R  restart      P  pause',
                 position=(-0.87, -0.46), scale=1.4, color=color.rgb(210, 210, 210))
message_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=4,
                    color=color.rgb(255, 90, 90))

# ------------------------------------------------------------------ #
#  game state
# ------------------------------------------------------------------ #
snake = []               # list of (x, y) grid cells, head first
body = []                # body[i] is the Entity of snake[i]
direction = (0, 1)
queued = []              # buffered steering input
score = 0
step_delay = START_DELAY
move_timer = 0.0
game_over = False
paused = False
food = (0, 0)
food_entity = None


def update_ui():
    score_text.text = 'Score: {}'.format(score)
    speed_text.text = 'Speed: {:.1f} cells / second'.format(1.0 / step_delay)


def spawn_food():
    global food
    taken = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in taken]
    if not free:
        end_game(True)
        return
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.8, position=cell_pos(*food),
                             color=FOOD_COLOR)
    else:
        food_entity.position = cell_pos(*food)


def end_game(won=False):
    global game_over
    game_over = True
    message_text.text = 'YOU WIN!   Press R to play again' if won \
        else 'GAME OVER   Press R to restart'
    message_text.color = color.rgb(120, 255, 255) if won else color.rgb(255, 90, 90)


def reset_game():
    global snake, body, direction, queued, score, step_delay
    global move_timer, game_over, paused, food, food_entity

    for e in body:
        destroy(e)
    body = []
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None

    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    direction = (0, 1)
    queued = []
    score = 0
    step_delay = START_DELAY
    move_timer = 0.0
    game_over = False
    paused = False

    for i, cell in enumerate(snake):
        body.append(make_segment(cell, is_head=(i == 0)))

    food = (-1, -1)
    spawn_food()
    message_text.text = ''
    update_ui()


def sync_entities():
    for i, e in enumerate(body):
        e.position = cell_pos(*snake[i])


# ------------------------------------------------------------------ #
#  one snake step
# ------------------------------------------------------------------ #
def do_step():
    global direction, score, step_delay, move_timer

    if queued:
        direction = queued.pop(0)

    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game()
        return

    # self (tail cell is not counted when the snake does not grow)
    check = snake[:-1] if (nx, ny) != food else snake
    if (nx, ny) in check:
        end_game()
        return

    if (nx, ny) == food:
        score += 1
        snake.insert(0, (nx, ny))
        body.insert(0, make_segment((nx, ny), True))
        body[1].color = BODY_COLOR
        body[1].scale = 0.86
        step_delay = max(MIN_DELAY, step_delay - SPEED_STEP)
        spawn_food()
        update_ui()
    else:
        snake.insert(0, snake.pop())          # recycle tail cell as new head
        snake[0] = (nx, ny)
        body[0].color = HEAD_COLOR
        body[0].scale = 0.92
        body[-1].color = BODY_COLOR
        body[-1].scale = 0.86

    sync_entities()


def update():
    global move_timer, paused

    if food_entity is not None:
        food_entity.rotation_y += time.deltaTime * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 4)) * 0.18

    if game_over or paused:
        return

    move_timer += time.deltaTime
    while move_timer >= step_delay and not game_over:
        move_timer -= step_delay
        do_step()


# ------------------------------------------------------------------ #
#  input
# ------------------------------------------------------------------ #
KEYMAP = {
    'up arrow':    (0, 1),  'w': (0, 1),
    'down arrow':  (0, -1), 's': (0, -1),
    'left arrow':  (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0),  'd': (1, 0),
}


def queue_direction(d):
    last = queued[-1] if queued else direction
    if d == last or (d[0] == -last[0] and d[1] == -last[1]):
        return
    if len(queued) < 2:
        queued.append(d)


def input(key):
    if key == 'r':
        reset_game()
        return
    if key == 'p':
        if not game_over:
            paused = not paused
            message_text.text = 'PAUSED   press P to continue' if paused else ''
            message_text.color = color.rgb(255, 235, 120)
        return
    if key == 'escape':
        application.quit()
        return
    if key in KEYMAP:
        if not game_over and not paused:
            queue_direction(KEYMAP[key])


# ------------------------------------------------------------------ #
reset_game()
app.run()
