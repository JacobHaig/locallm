from ursina import Ursina, Entity, Text, color, camera, time
import random

app = Ursina()

GRID = 20
CELL = 1.0
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.07

camera.position = (0, 22, -15)
camera.rotation_x = -58
camera.fov = 60

board = Entity(model='plane', scale=(GRID, GRID), color=color.dark_gray, position=(0, 0, 0))
for i in range(GRID):
    for j in range(GRID):
        c = color.gray if (i + j) % 2 == 0 else color.dark_gray
        Entity(model='plane', scale=(0.96, 0.96), color=c, position=(i - 9.5, 0.01, j - 9.5))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
over_text = Text(text='', position=(-0.35, 0.0), scale=3, color=color.red)

snake = []
direction = (1, 0)
food = None
food_entity = None
snake_entities = []
score = 0
interval = BASE_INTERVAL
move_timer = 0.0
game_over = False


def world_pos(cell):
    return (cell[0] - 9.5, 0.5, cell[1] - 9.5)


def rebuild_snake():
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    for idx, cell in enumerate(snake):
        c = color.lime if idx == 0 else color.green
        e = Entity(model='cube', position=world_pos(cell), scale=0.9, color=c)
        snake_entities.append(e)


def spawn_food():
    global food, food_entity
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in snake]
    food = random.choice(free)
    if food_entity:
        food_entity.destroy()
    food_entity = Entity(model='cube', position=(food[0] - 9.5, 0.5, food[1] - 9.5), scale=0.8, color=color.red)


def update_score_text():
    score_text.text = f'Score: {score}'


def restart():
    global snake, direction, score, interval, move_timer, game_over
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    score = 0
    interval = BASE_INTERVAL
    move_timer = 0.0
    game_over = False
    over_text.text = ''
    spawn_food()
    rebuild_snake()
    update_score_text()


def set_direction(dx, dz):
    global direction
    if game_over:
        return
    if len(snake) > 1 and (dx, dz) == (-direction[0], -direction[1]):
        return
    direction = (dx, dz)


def step():
    global snake, score, interval, game_over
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over = True
        over_text.text = 'GAME OVER\nPress R'
        return
    if new_head in snake:
        game_over = True
        over_text.text = 'GAME OVER\nPress R'
        return

    if new_head == food:
        score += 1
        interval = max(MIN_INTERVAL, BASE_INTERVAL - score * 0.012)
        snake = [new_head] + snake
        spawn_food()
    else:
        snake = [new_head] + snake[:-1]

    rebuild_snake()
    update_score_text()


def input(key):
    if key == 'r':
        restart()
        return
    if key in ('left arrow', 'a'):
        set_direction(-1, 0)
    elif key in ('right arrow', 'd'):
        set_direction(1, 0)
    elif key in ('up arrow', 'w'):
        set_direction(0, 1)
    elif key in ('down arrow', 's'):
        set_direction(0, -1)


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= interval:
        move_timer = 0.0
        step()


restart()
app.run()
