from ursina import *
import random
import time

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 40)

camera.position = (0, 21, -19)
camera.rotation_x = 55

# checkerboard floor
for gx in range(GRID):
    for gz in range(GRID):
        col = color.rgb(55, 115, 55) if (gx + gz) % 2 == 0 else color.rgb(45, 95, 45)
        Entity(model='cube', scale=(1, 0.1, 1),
               position=(gx - GRID / 2 + 0.5, -0.05, gz - GRID / 2 + 0.5),
               color=col, collider=None)

# walls
wall_color = color.rgb(130, 95, 60)
L = GRID / 2 + 0.25
for pos, sc in [((0, 0.4, -L), (GRID + 1, 0.8, 0.5)),
                ((0, 0.4,  L), (GRID + 1, 0.8, 0.5)),
                ((-L, 0.4, 0), (0.5, 0.8, GRID + 1)),
                (( L, 0.4, 0), (0.5, 0.8, GRID + 1))]:
    Entity(model='cube', position=pos, scale=sc, color=wall_color, collider=None)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5, color=color.red)


def cell_pos(c):
    return (c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)


snake = []
snake_entities = []
food = None
food_entity = None
direction = (1, 0)
input_dir = (1, 0)
score = 0
interval = 0.18
last_step = 0.0
running = True


def spawn_food():
    global food, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        end_game('You Win!')
        return
    food = random.choice(free)
    if food_entity:
        food_entity.position = cell_pos(food)
    else:
        food_entity = Entity(model='cube', scale=0.8, color=color.red,
                             position=cell_pos(food))


def end_game(msg):
    global running
    running = False
    game_over_text.text = msg + '\nPress R to restart'


def reset():
    global snake, snake_entities, direction, input_dir, score, interval
    global running, last_step, food, food_entity
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    input_dir = (1, 0)
    score = 0
    interval = 0.18
    running = True
    food = None
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    for i, c in enumerate(snake):
        col = color.rgb(80, 220, 80) if i == 0 else color.rgb(40, 160, 60)
        snake_entities.append(
            Entity(model='cube', scale=0.9, position=cell_pos(c), color=col))
    spawn_food()
    last_step = time.time()


def step():
    global direction, score, interval, running
    if input_dir != (-direction[0], -direction[1]):
        direction = input_dir

    head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    hx, hz = head
    eating = (head == food)
    body = snake if eating else snake[:-1]

    if not (0 <= hx < GRID and 0 <= hz < GRID) or head in body:
        end_game('Game Over!')
        return

    snake.insert(0, head)
    snake_entities.insert(0, Entity(model='cube', scale=0.9,
                                    position=cell_pos(head),
                                    color=color.rgb(80, 220, 80)))
    if eating:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        interval = max(0.07, 0.18 - 0.004 * score)
        spawn_food()
    else:
        snake.pop()
        destroy(snake_entities.pop())


def on_key_down(key):
    global input_dir
    if key in (Keys.up, Keys.w):
        input_dir = (0, 1)
    elif key in (Keys.down, Keys.s):
        input_dir = (0, -1)
    elif key in (Keys.left, Keys.a):
        input_dir = (-1, 0)
    elif key in (Keys.right, Keys.d):
        input_dir = (1, 0)
    elif key == Keys.r and not running:
        reset()


def update():
    global last_step
    if running:
        now = time.time()
        if now - last_step >= interval:
            last_step = now
            step()


reset()
app.run()
