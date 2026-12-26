from ursina import *
import random

GRID = 20
CELL = 1.0
START_INTERVAL = 0.28
MIN_INTERVAL = 0.06

app = Ursina()
window.title = "3D Snake"
window.width = 900
window.height = 900
window.fps = 60

camera.position = (0, -18, 16)
camera.look_at(0, 0, 0)

# Board
for i in range(GRID):
    for j in range(GRID):
        c = color.light_gray if (i + j) % 2 == 0 else color.dark_gray
        Entity(model='cube',
               position=(i - 9.5, j - 9.5, 0),
               scale=(0.95, 0.95, 0.2),
               color=c)

score_text = Text(text='Score: 0', position=(0, 11.3, 0.5), scale=2, color=color.white)
game_over_text = Text(text='Game Over - Press R', position=(0, 0, 2), scale=3, color=color.red, visible=False)

snake_entities = []
food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.red)

score = 0
snake = []
direction = (0, 1)
food = (0, 0)
game_over = False
step_timer = 0.0
interval = START_INTERVAL


def cell_to_world(cell):
    return (cell[0] - 9.5, cell[1] - 9.5)


def spawn_food():
    global food
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in snake]
    food = random.choice(free)
    x, y = cell_to_world(food)
    food_entity.position = (x, y, 0.6)


def reset():
    global score, snake, direction, game_over, step_timer, interval
    score = 0
    snake = [(9, 9), (9, 8), (9, 7)]
    direction = (0, 1)
    game_over = False
    step_timer = 0.0
    interval = START_INTERVAL
    game_over_text.visible = False
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    spawn_food()
    update_snake_entities()
    update_score_text()


def update_score_text():
    score_text.text = f'Score: {score}'


def update_snake_entities():
    for i, cell in enumerate(snake):
        x, y = cell_to_world(cell)
        if i < len(snake_entities):
            snake_entities[i].position = (x, y, 0.55)
        else:
            e = Entity(model='cube', position=(x, y, 0.55), scale=(0.9, 0.9, 0.9), color=color.green)
            snake_entities.append(e)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())


def move():
    global snake, score, game_over, interval, food
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        game_over_text.visible = True
        return

    body_set = set(snake)
    if new_head in body_set:
        # Allow moving into the tail cell only if the tail will move away
        if new_head == snake[-1] and new_head != food:
            pass
        else:
            game_over = True
            game_over_text.visible = True
            return

    eating = new_head == food
    if eating:
        score += 1
        interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.008)
        snake = [new_head] + snake
        spawn_food()
    else:
        snake = [new_head] + snake[:-1]

    update_snake_entities()
    update_score_text()


def update():
    global direction, step_timer, game_over

    if game_over:
        if keys['r']:
            reset()
        return

    desired = None
    if keys['up'] or keys['w']:
        desired = (0, 1)
    elif keys['down'] or keys['s']:
        desired = (0, -1)
    elif keys['left'] or keys['a']:
        desired = (-1, 0)
    elif keys['right'] or keys['d']:
        desired = (1, 0)

    if desired is not None:
        if desired != direction and desired != (-direction[0], -direction[1]):
            direction = desired

    step_timer += time.dt
    if step_timer >= interval:
        step_timer -= interval
        move()


reset()
app.run()
