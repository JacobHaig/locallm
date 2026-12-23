from ursina import Ursina, Entity, Text, color, camera, destroy, time
import random

app = Ursina()

GRID = 20
CELL = 1.0

# Board
Entity(model='cube', scale=(GRID, 0.5, GRID), color=color.dark_gray, position=(0, -0.25, 0))
for i in range(GRID + 1):
    w = i - GRID / 2
    Entity(model='cube', scale=(0.06, 0.06, GRID), color=color.gray, position=(w, 0.03, 0))
    Entity(model='cube', scale=(GRID, 0.06, 0.06), color=color.gray, position=(0, 0.03, w))

camera.position = (0, 24, -17)
camera.look_at(0, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-1, 0))
controls_text = Text(text='Arrows / WASD steer   |   R restart', position=(0, -0.45), scale=1.5, color=color.gray, origin=(0, 0))
game_over_text = Text(text='GAME OVER - Press R', position=(0, 0.1), scale=4, color=color.red, origin=(0, 0), visible=False)

food = Entity(model='cube', scale=0.8, color=color.red)

body = []
snake_entities = []
dir = (1, 0)
pending = []
food_pos = (0, 0)
score = 0
interval = 0.18
move_timer = 0.0
game_over = False

HEAD_COLOR = color.yellow
BODY_COLOR = color.green


def cell_pos(x, z):
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def spawn_food():
    global food_pos
    occupied = set(body)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    food_pos = random.choice(free)
    food.position = cell_pos(*food_pos)


def restart():
    global body, dir, pending, score, interval, move_timer, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    body = [(9, 10), (8, 10), (7, 10)]
    dir = (1, 0)
    pending = []
    score = 0
    interval = 0.18
    move_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()
    for i, (x, z) in enumerate(body):
        e = Entity(model='cube', scale=0.9, color=HEAD_COLOR if i == 0 else BODY_COLOR, position=cell_pos(x, z))
        snake_entities.append(e)


def step():
    global dir, score, interval, game_over
    if pending:
        cand = pending.pop(0)
        if cand != (-dir[0], -dir[1]) and cand != dir:
            dir = cand

    nx, nz = body[0][0] + dir[0], body[0][1] + dir[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over = True
        game_over_text.visible = True
        return

    eating = (nx, nz) == food_pos
    occupied = set(body if eating else body[:-1])
    if (nx, nz) in occupied:
        game_over = True
        game_over_text.visible = True
        return

    body.insert(0, (nx, nz))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(0.06, 0.18 - score * 0.006)
        spawn_food()
    else:
        body.pop()

    while len(snake_entities) < len(body):
        e = Entity(model='cube', scale=0.9, color=BODY_COLOR, position=cell_pos(*body[-1]))
        snake_entities.append(e)
    while len(snake_entities) > len(body):
        destroy(snake_entities.pop())

    for i, (x, z) in enumerate(body):
        snake_entities[i].position = cell_pos(x, z)
        snake_entities[i].color = HEAD_COLOR if i == 0 else BODY_COLOR


def input(key):
    if key == 'r':
        restart()
        return
    if game_over:
        return
    mapping = {
        'up': (0, -1), 'w': (0, -1),
        'down': (0, 1), 's': (0, 1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        pending.append(mapping[key])


def update():
    food.scale = 0.8 + 0.12 * (1 + time.time % 1) * 0.5
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= interval:
        move_timer = 0.0
        step()


restart()
app.run()
