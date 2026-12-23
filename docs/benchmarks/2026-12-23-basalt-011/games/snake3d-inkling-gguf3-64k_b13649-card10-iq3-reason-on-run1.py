import random
import time
from ursina import Ursina, Entity, Text, Vec3, color, held_keys

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.06
START_DIRECTION = (1, 0)

app = Ursina()

board = Entity(model='cube', scale=(GRID, 0.4, GRID), color=color.dark_gray, position=(0, 0, 0))
border_color = color.gray
Entity(model='cube', scale=(GRID + 0.6, 0.7, 0.5), color=border_color, position=(0, 0.35, -GRID / 2 - 0.25))
Entity(model='cube', scale=(GRID + 0.6, 0.7, 0.5), color=border_color, position=(0, 0.35, GRID / 2 + 0.25))
Entity(model='cube', scale=(0.5, 0.7, GRID + 0.6), color=border_color, position=(-GRID / 2 - 0.25, 0.35, 0))
Entity(model='cube', scale=(0.5, 0.7, GRID + 0.6), color=border_color, position=(GRID / 2 + 0.25, 0.35, 0))

app.camera.position = Vec3(0, 27, 19)
app.camera.look_at(Vec3(0, 0, 0))

score_text = Text(text='Score: 0', position=(0, 0.42), scale=2.5, color=color.white)
over_text = Text(text='', position=(0, 0.02), scale=4, color=color.red)
help_text = Text(text='Arrow keys / WASD: steer   R: restart', position=(0, -0.45), scale=1.5, color=color.white)

snake = []
direction = START_DIRECTION
desired_dir = START_DIRECTION
food = None
score = 0
move_interval = START_INTERVAL
step_timer = 0.0
game_over = False
r_was_held = False
last_time = time.time()

head_ent = None
body_entities = []
food_ent = None


def key_down(name):
    try:
        return bool(held_keys.get(name))
    except AttributeError:
        try:
            return name in held_keys
        except TypeError:
            return False


def cell_to_pos(cell):
    i, j = cell
    return Vec3(i - (GRID - 1) / 2, 0.65, j - (GRID - 1) / 2)


def spawn_food():
    global food, game_over
    occupied = set(snake)
    free = [(i, j) for j in range(GRID) for i in range(GRID) if (i, j) not in occupied]
    if not free:
        food = None
        game_over = True
        over_text.text = 'BOARD FULL - press R'
        if food_ent is not None:
            food_ent.position = Vec3(0, -10, 0)
        return
    food = random.choice(free)
    food_ent.position = cell_to_pos(food)


def update_snake_entities():
    needed = len(snake) - 1
    while len(body_entities) < needed:
        body_entities.append(Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.dark_green))
    while len(body_entities) > needed:
        body_entities.pop().destroy()
    head_ent.position = cell_to_pos(snake[0])
    for idx, cell in enumerate(snake[1:]):
        body_entities[idx].position = cell_to_pos(cell)


def restart():
    global snake, direction, desired_dir, food, score, move_interval, step_timer
    global game_over, r_was_held, last_time, head_ent, body_entities, food_ent

    for e in body_entities:
        e.destroy()
    body_entities = []

    if head_ent is not None:
        head_ent.destroy()
    if food_ent is not None:
        food_ent.destroy()

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = START_DIRECTION
    desired_dir = START_DIRECTION
    score = 0
    move_interval = START_INTERVAL
    step_timer = 0.0
    game_over = False
    r_was_held = False
    last_time = time.time()

    head_ent = Entity(model='cube', scale=(0.95, 0.95, 0.95), color=color.green)
    food_ent = Entity(model='cube', scale=(0.75, 0.75, 0.75), color=color.red)

    score_text.text = 'Score: 0'
    over_text.text = ''

    spawn_food()
    update_snake_entities()


def step():
    global snake, score, move_interval, game_over

    if game_over:
        return

    head_i, head_j = snake[0]
    new_i = head_i + direction[0]
    new_j = head_j + direction[1]
    new_head = (new_i, new_j)
    eating = new_head == food

    if new_i < 0 or new_i >= GRID or new_j < 0 or new_j >= GRID:
        game_over = True
        over_text.text = 'GAME OVER - press R'
        return

    collision_set = set(snake) if eating else set(snake[:-1])
    if new_head in collision_set:
        game_over = True
        over_text.text = 'GAME OVER - press R'
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        move_interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.015)
        score_text.text = 'Score: %d' % score
        spawn_food()
    else:
        snake.pop()

    update_snake_entities()


def update():
    global step_timer, last_time, direction, desired_dir, game_over, r_was_held

    now = time.time()
    dt = now - last_time
    last_time = now

    r_held = key_down('r')
    if r_held and not r_was_held:
        restart()
        r_was_held = True
        return
    r_was_held = r_held

    if game_over:
        return

    d = None
    if key_down('arrow_up') or key_down('w'):
        d = (0, -1)
    elif key_down('arrow_down') or key_down('s'):
        d = (0, 1)
    elif key_down('arrow_left') or key_down('a'):
        d = (-1, 0)
    elif key_down('arrow_right') or key_down('d'):
        d = (1, 0)

    if d is not None:
        desired_dir = d
        is_opposite = desired_dir[0] == -direction[0] and desired_dir[1] == -direction[1]
        if not is_opposite:
            direction = desired_dir

    step_timer += dt
    if step_timer >= move_interval:
        step_timer = 0.0
        step()


restart()
app.update.on_activate = update
app.run()
