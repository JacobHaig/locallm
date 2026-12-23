from ursina import *
import random
import math

GRID = 20
CENTER = 9.5  # cell (0,0) -> world (-9.5, -9.5)

app = Ursina()

scene.color = color.rgb(0.05, 0.05, 0.10)

DirectionalLight(rotation=(45, -45, 0))

camera.position = (0, 20, 16)
camera.rotation_x = -52

# --- board ---
board_color = color.rgb(0.10, 0.10, 0.16)
line_color = color.rgb(0.22, 0.22, 0.34)
Entity(model='cube', scale=(GRID + 0.5, 1, GRID + 0.5), position=(0, -0.51, 0), color=board_color)
for i in range(GRID + 1):
    p = i - 10
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.01, p), color=line_color)
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.01, 0), color=line_color)

frame_color = color.rgb(0.38, 0.38, 0.50)
frame_y = 0.2
frame_z = 10.25
Entity(model='cube', scale=(GRID + 1.2, 0.4, 0.4), position=(0, frame_y, frame_z), color=frame_color)
Entity(model='cube', scale=(GRID + 1.2, 0.4, 0.4), position=(0, frame_y, -frame_z), color=frame_color)
Entity(model='cube', scale=(0.4, 0.4, GRID + 1.2), position=(frame_z, frame_y, 0), color=frame_color)
Entity(model='cube', scale=(0.4, 0.4, GRID + 1.2), position=(-frame_z, frame_y, 0), color=frame_color)

# --- HUD ---
score_text = Text(text='Score: 0', position=(-0.85, 0.42), scale=2, color=color.white)
hint_text = Text(text='Arrow keys / WASD steer   |   R restarts', position=(-0.85, -0.42), scale=1, color=color.gray)
game_over_text = Text(text='', position=(0, 0.1), origin=(0, 0), scale=3, color=color.yellow, visible=False)

# --- game state ---
snake = []
snake_entities = []
food = None
food_entity = None
direction = (1, 0)
pending_queue = []
score = 0
move_timer = 0
state = 'playing'


def cell_world(cell):
    return (cell[0] - CENTER, 0.5, cell[1] - CENTER)


def current_interval():
    return max(0.07, 0.16 - score * 0.005)


def update_score_text():
    score_text.text = 'Score: ' + str(score)


def random_free_cell():
    occupied = set(snake)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    if not free:
        return None
    return random.choice(free)


def position_food():
    if food_entity is not None and food is not None:
        x, y, z = cell_world(food)
        food_entity.position = (x, y, z)


def update_snake_entities():
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=(0, 0.5, 0), color=color.green)
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for i, cell in enumerate(snake):
        e = snake_entities[i]
        x, y, z = cell_world(cell)
        e.position = (x, y, z)
        e.color = color.lime if i == 0 else color.green


def queue_direction(d):
    base = pending_queue[-1] if pending_queue else direction
    if d == base:
        return
    if d == (-base[0], -base[1]):
        return
    if len(pending_queue) < 3:
        pending_queue.append(d)


def game_over():
    global state
    if state != 'playing':
        return
    state = 'gameover'
    game_over_text.text = 'GAME OVER    Score: {}    Press R to restart'.format(score)
    game_over_text.visible = True


def reset():
    global snake, direction, pending_queue, score, food, state, move_timer, food_entity, snake_entities
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_queue = []
    score = 0
    move_timer = 0
    state = 'playing'
    game_over_text.visible = False
    update_score_text()
    food = random_free_cell()
    if food_entity is None:
        food_entity = Entity(model='cube', color=color.red, scale=(0.8, 0.8, 0.8), position=(0, 0.5, 0))
    position_food()
    update_snake_entities()


def step():
    global direction, food, score
    if pending_queue:
        direction = pending_queue.pop(0)
    hx, hy = snake[0]
    new_head = (hx + direction[0], hy + direction[1])
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return
    eating = (new_head == food)
    body = snake if eating else snake[:-1]
    if new_head in body:
        game_over()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        update_score_text()
        food = random_free_cell()
        if food is None:
            update_snake_entities()
            game_over()
            return
        position_food()
    else:
        snake.pop()
    update_snake_entities()


def input(key):
    k = key.lower()
    if 'arrow' in k:
        k = k.replace('arrow', '').replace(' ', '').replace('-', '')
    if k == 'r':
        reset()
        return
    if state != 'playing':
        return
    if k in ('up', 'w'):
        queue_direction((0, -1))
    elif k in ('down', 's'):
        queue_direction((0, 1))
    elif k in ('left', 'a'):
        queue_direction((-1, 0))
    elif k in ('right', 'd'):
        queue_direction((1, 0))


def update():
    if state == 'playing':
        move_timer += time.dt
        if move_timer >= current_interval():
            move_timer = 0
            step()
    if food_entity is not None:
        food_entity.rotation_y += time.dt * 2.0
        s = 0.8 + 0.15 * math.sin(time.time * 5.0)
        food_entity.scale = (s, s, s)


reset()
app.run()
