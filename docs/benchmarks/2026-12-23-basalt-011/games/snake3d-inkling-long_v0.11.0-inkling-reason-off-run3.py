from ursina import Ursina, Entity, Text, color, camera, time, destroy
import random

app = Ursina()

GRID = 20
HALF = GRID / 2
START_INTERVAL = 0.18
MIN_INTERVAL = 0.06

# Board
board = Entity(model='cube', scale=(GRID, 0.2, GRID), color=color.dark_gray, y=-0.11)
for k in range(GRID + 1):
    x = k - HALF
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(x, 0.01, 0), color=color.gray)
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.01, x), color=color.gray)

wall_color = color.orange
Entity(model='cube', scale=(GRID + 0.5, 1, 0.5), position=(0, 0.5, -HALF - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 0.5, 1, 0.5), position=(0, 0.5, HALF + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 0.5), position=(-HALF - 0.25, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 0.5), position=(HALF + 0.25, 0.5, 0), color=wall_color)

camera.position = (0, 24, 14)
camera.rotation_x = -60

score_text = Text(text='Score: 0', position=(-0.85, 0.85), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=4, color=color.red)

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = None
food = None
food_cell = None
score = 0
game_over = False
move_timer = 0
move_interval = START_INTERVAL


def cell_to_world(i, j):
    return (i - HALF + 0.5, 0.5, j - HALF + 0.5)


def random_free_cell():
    occupied = set(snake)
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    return random.choice(free)


def spawn_food():
    global food, food_cell
    if food:
        destroy(food)
    food_cell = random_free_cell()
    food = Entity(model='cube', scale=0.6, color=color.red, position=cell_to_world(*food_cell))


def update_score_text():
    score_text.text = f'Score: {score}'


def reset():
    global snake, snake_entities, direction, pending_direction, food, food_cell
    global score, game_over, move_timer, move_interval

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food:
        destroy(food)
        food = None

    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_direction = None
    snake_entities = []
    for idx, (i, j) in enumerate(snake):
        e = Entity(model='cube', scale=0.9, color=color.lime if idx == 0 else color.green,
                   position=cell_to_world(i, j))
        snake_entities.append(e)

    score = 0
    game_over = False
    move_timer = 0
    move_interval = START_INTERVAL
    game_over_text.text = ''
    update_score_text()
    spawn_food()


def step():
    global direction, pending_direction, snake, score, move_interval, game_over

    if pending_direction and not (pending_direction[0] == -direction[0] and pending_direction[1] == -direction[1]):
        direction = pending_direction
    pending_direction = None

    head = snake[0]
    ni = head[0] + direction[0]
    nj = head[1] + direction[1]

    if ni < 0 or ni >= GRID or nj < 0 or nj >= GRID or (ni, nj) in set(snake):
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R'
        return

    snake.insert(0, (ni, nj))

    if (ni, nj) == food_cell:
        score += 1
        move_interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.008)
        update_score_text()
        spawn_food()
        e = Entity(model='cube', scale=0.9, color=color.green, position=cell_to_world(*snake[-1]))
        snake_entities.append(e)
    else:
        snake.pop()
        destroy(snake_entities.pop())

    for idx, (i, j) in enumerate(snake):
        snake_entities[idx].position = cell_to_world(i, j)
    snake_entities[0].color = color.lime


def key_down(key):
    global pending_direction, game_over

    if key == 'r':
        reset()
        return
    if game_over:
        return

    if key in ('up', 'w'):
        pending_direction = (0, -1)
    elif key in ('down', 's'):
        pending_direction = (0, 1)
    elif key in ('left', 'a'):
        pending_direction = (-1, 0)
    elif key in ('right', 'd'):
        pending_direction = (1, 0)


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        step()


reset()
app.run()
