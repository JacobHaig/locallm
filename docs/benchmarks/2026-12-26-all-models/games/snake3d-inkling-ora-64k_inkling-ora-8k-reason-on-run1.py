from Ursina import *
from random import randint

GRID = 20
INITIAL_SPEED = 0.24
MIN_SPEED = 0.075
START_DIR = (1, 0)

# Camera / scene
Entity(model='directional light', rotation=(45, -30))
camera = Entity(model='camera', position=(0, 16, -12), look_at=(0, 0, 0))

# Board
board = Entity(model='cube', scale=(GRID, 0.3, GRID), y=-0.15, color=color.rgb(0.05, 0.08, 0.05))
for i in range(1, GRID):
    z = i - GRID // 2 - 0.5
    x = i - GRID // 2 - 0.5
    Entity(model='cube', scale=(0.05, 0.05, GRID), position=(x, 0.02, 0), color=color.rgb(0.18, 0.28, 0.18))
    Entity(model='cube', scale=(GRID, 0.05, 0.05), position=(0, 0.02, z), color=color.rgb(0.18, 0.28, 0.18))

wall_color = color.rgb(0.55, 0.2, 0.2)
Entity(model='cube', scale=(GRID + 1, 1.1, 0.5), position=(0, 0.55, -10.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.1, 0.5), position=(0, 0.55, 10.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1.1, GRID + 1), position=(-10.25, 0.55, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.1, GRID + 1), position=(10.25, 0.55, 0), color=wall_color)

score_text = Entity(text='Score: 0', screen=True, anchor='top-left', scale=0.75, color=color.white, highlight=color.rgba(0, 0, 0, 0.45))
message_text = Entity(text='', screen=True, anchor='center', scale=2.2, color=color.yellow, background=True)

state = 'playing'
body = []
body_entities = []
dir = START_DIR
pending_dir = START_DIR
food = None
food_entity = None
score = 0
speed = INITIAL_SPEED
move_timer = 0.0


def cell_to_pos(cell):
    x = cell[0] - GRID / 2 + 0.5
    z = cell[1] - GRID / 2 + 0.5
    return x, 0.45, z


def update_score_text():
    score_text.text = 'Score: {}'.format(score)


def update_body_entities():
    while len(body_entities) < len(body):
        body_entities.append(Entity(model='cube', scale=0.86, color=color.green))
    for i, (x, y, z) in enumerate([cell_to_pos(c) for c in body]):
        entity = body_entities[i]
        entity.position = (x, y, z)
        if i == 0:
            entity.color = color.rgb(0.2, 0.9, 0.25)
        else:
            t = i / max(1, len(body) - 1)
            entity.color = color.rgb(0.05, 0.55 + 0.25 * (1 - t), 0.05)


def spawn_food():
    global food, food_entity
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None

    occupied = set(body)
    cells = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    if not cells:
        food = None
        return
    food = cells[randint(0, len(cells) - 1)]
    x, y, z = cell_to_pos(food)
    food_entity = Entity(model='cube', scale=0.62, position=(x, y, z), color=color.red)


def update_food_visual():
    if food_entity is not None:
        food_entity.rotation = (0, (food_entity.rotation.y + dt * 160) % 360, 0)


def game_over(reason):
    global state, message_text
    state = 'over'
    message_text.text = '{}\nPress R to restart'.format(reason)


def restart():
    global state, body, dir, pending_dir, food, food_entity, score, speed, move_timer, message_text

    for entity in body_entities:
        destroy(entity)
    body_entities.clear()
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None

    state = 'playing'
    body = [(9, 9), (8, 9), (7, 9)]
    dir = START_DIR
    pending_dir = dir
    score = 0
    speed = INITIAL_SPEED
    move_timer = 0.0
    message_text.text = ''
    spawn_food()
    update_body_entities()
    update_score_text()


def step():
    global state, body, dir, pending_dir, food, food_entity, score, speed, move_timer, message_text

    # Discard any invalid queued turn before applying it.
    if pending_dir == (-dir[0], -dir[1]):
        pending_dir = dir
    if pending_dir != dir:
        dir = pending_dir

    head = body[0]
    new_head = (head[0] + dir[0], head[1] + dir[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over('Game Over - Wall')
        return

    occupied = set(body)
    if new_head in occupied and new_head != body[-1]:
        game_over('Game Over - Self')
        return

    if new_head == food:
        score += 1
        speed = max(MIN_SPEED, speed - 0.012)
        body = [new_head] + body
        spawn_food()
    else:
        body = [new_head] + body[1:]

    update_body_entities()
    update_score_text()
    move_timer = speed


def input(key):
    if key == 'r':
        restart()
        return
    if state != 'playing':
        return

    direction_map = {
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
        'up': (0, -1), 'w': (0, -1),
        'down': (0, 1), 's': (0, 1),
    }
    direction = direction_map.get(key)
    if direction is None:
        return

    effective = pending_dir
    if direction == effective:
        return
    if direction == (-effective[0], -effective[1]):
        return
    pending_dir = direction


def update():
    global move_timer

    update_food_visual()

    if state != 'playing':
        return

    move_timer -= dt
    while move_timer <= 0:
        step()
        if state != 'playing':
            return
        move_timer += speed


restart()

app = Ursina()
app.run()
