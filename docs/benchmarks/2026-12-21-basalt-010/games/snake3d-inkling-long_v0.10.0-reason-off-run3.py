from ursina import Ursina, Entity, Text, color, camera, destroy
import random

app = Ursina()

N = 20
HALF = N / 2
app.window.title = 'Snake'

camera.position = (0, 24, 15)
camera.rotation_x = -52

# Board
Entity(model='plane', scale=(N, 1, N), color=color.rgb(18, 28, 22), position=(0, -0.05, 0))
for i in range(N + 1):
    Entity(model='cube', scale=(N, 0.02, 0.04), color=color.rgb(38, 55, 45), position=(0, 0.01, i - HALF))
    Entity(model='cube', scale=(0.04, 0.02, N), color=color.rgb(38, 55, 45), position=(i - HALF, 0.01, 0))

wall_color = color.rgb(95, 75, 55)
Entity(model='cube', scale=(N + 1, 1, 0.5), color=wall_color, position=(0, 0.5, -HALF - 0.25))
Entity(model='cube', scale=(N + 1, 1, 0.5), color=wall_color, position=(0, 0.5, HALF + 0.25))
Entity(model='cube', scale=(0.5, 1, N + 1), color=wall_color, position=(-HALF - 0.25, 0.5, 0))
Entity(model='cube', scale=(0.5, 1, N + 1), color=wall_color, position=(HALF + 0.25, 0.5, 0))

score_text = Text(text='Score: 0', position=(-0.9, 0.45), scale=2, color=color.white, origin=(-1, 0))
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), origin=(0, 0), scale=4, color=color.red, visible=False)

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food = None
food_cell = None
score = 0
game_over = False
step_interval = 0.18
timer = 0.0


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(i, j) for i in range(N) for j in range(N) if (i, j) not in occupied]
    if not free:
        food = None
        food_cell = None
        return
    food_cell = random.choice(free)
    i, j = food_cell
    food = Entity(model='cube', color=color.red, scale=0.7, position=(i - HALF + 0.5, 0.5, j - HALF + 0.5))


def reset():
    global snake, snake_entities, direction, pending_direction, food, food_cell
    global score, game_over, step_interval, timer

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food is not None:
        destroy(food)
        food = None
    food_cell = None

    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    step_interval = 0.18
    timer = 0.0
    game_over_text.visible = False
    update_score()

    for i, j in snake:
        e = Entity(model='cube', color=color.rgb(60, 220, 90), scale=0.9, position=(i - HALF + 0.5, 0.5, j - HALF + 0.5))
        snake_entities.append(e)

    spawn_food()


def step():
    global direction, snake, score, step_interval, game_over, food, food_cell

    if game_over:
        return

    if pending_direction != (-direction[0], -direction[1]):
        direction = pending_direction

    head = snake[0]
    ni = head[0] + direction[0]
    nj = head[1] + direction[1]

    if ni < 0 or ni >= N or nj < 0 or nj >= N:
        game_over = True
        game_over_text.visible = True
        return

    if (ni, nj) in set(snake):
        game_over = True
        game_over_text.visible = True
        return

    snake.insert(0, (ni, nj))

    if (ni, nj) == food_cell:
        score += 1
        update_score()
        step_interval = max(0.06, step_interval - 0.01)
        if food is not None:
            destroy(food)
        spawn_food()
    else:
        snake.pop()
        if snake_entities:
            destroy(snake_entities.pop())

    while len(snake_entities) < len(snake):
        e = Entity(model='cube', color=color.rgb(60, 220, 90), scale=0.9, position=(0, 0.5, 0))
        snake_entities.append(e)

    for e, (i, j) in zip(snake_entities, snake):
        e.position = (i - HALF + 0.5, 0.5, j - HALF + 0.5)


def input(key):
    global pending_direction, game_over

    k = key.lower() if isinstance(key, str) else key

    if k == 'r':
        reset()
        return

    if game_over:
        return

    mapping = {
        'up': (0, -1), 'w': (0, -1),
        'down': (0, 1), 's': (0, 1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }

    if k in mapping:
        pending_direction = mapping[k]


def update(dt):
    global timer

    if food is not None:
        food.rotation_y += dt * 4

    if game_over:
        return

    timer += dt
    if timer >= step_interval:
        timer = 0.0
        step()


reset()
app.run()
