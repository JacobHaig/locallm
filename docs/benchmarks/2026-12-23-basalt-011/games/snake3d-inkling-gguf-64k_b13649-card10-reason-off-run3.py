from ursina import Ursina, Entity, Text, color, camera, held_keys
import random

app = Ursina()

GRID = 20
HALF = GRID / 2.0
START_INTERVAL = 0.18
MIN_INTERVAL = 0.05

camera.position = (0, 22, -15)
camera.look_at(0, 0, 0)

board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(25, 30, 40), position=(0, -0.05, 0))

for i in range(GRID + 1):
    pos = i - HALF
    Entity(model='cube', scale=(GRID, 0.02, 0.05), color=color.rgb(45, 55, 75), position=(0, 0.01, pos))
    Entity(model='cube', scale=(0.05, 0.02, GRID), color=color.rgb(45, 55, 75), position=(pos, 0.01, 0))

for sx, sz in [(0, -HALF), (0, HALF)]:
    Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.4), color=color.rgb(90, 110, 150), position=(sx, 0.3, sz))
for sx, sz in [(-HALF, 0), (HALF, 0)]:
    Entity(model='cube', scale=(0.4, 0.6, GRID + 0.6), color=color.rgb(90, 110, 150), position=(sx, 0.3, sz))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, anchor_x='left', anchor_y='top')
controls_text = Text(text='Arrows / WASD: steer   R: restart', position=(0, -0.45), scale=1.2, color=color.rgb(180, 190, 210), anchor_x='center', anchor_y='bottom')
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3, color=color.red, origin=(0, 0), visible=False)

snake = []
snake_entities = []
food = None
food_entity = None
direction = (1, 0)
score = 0
alive = True
step_timer = 0.0
step_interval = START_INTERVAL


def cell_to_world(cell):
    return (cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)


def free_cells():
    occupied = set(snake)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]


def spawn_food():
    global food, food_entity
    cells = free_cells()
    food = random.choice(cells)
    if food_entity is not None:
        food_entity.destroy()
    food_entity = Entity(model='cube', color=color.red, position=cell_to_world(food), scale=(0.7, 0.7, 0.7))


def make_snake_entities():
    global snake_entities
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    for i, cell in enumerate(snake):
        e = Entity(model='cube', color=color.lime if i == 0 else color.rgb(40, 160, 70), position=cell_to_world(cell), scale=(0.85, 0.85, 0.85))
        snake_entities.append(e)


def update_snake_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', color=color.rgb(40, 160, 70), position=cell_to_world(snake[-1]), scale=(0.85, 0.85, 0.85))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for i, (cell, e) in enumerate(zip(snake, snake_entities)):
        e.position = cell_to_world(cell)
        e.color = color.lime if i == 0 else color.rgb(40, 160, 70)


def reset():
    global snake, direction, score, alive, step_timer, step_interval
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    score = 0
    alive = True
    step_timer = 0.0
    step_interval = START_INTERVAL
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()
    make_snake_entities()


def game_over():
    global alive
    alive = False
    game_over_text.visible = True


def move():
    global snake, score, step_interval
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over()
        return

    will_eat = new_head == food

    if will_eat:
        if new_head in snake:
            game_over()
            return
        snake = [new_head] + snake
        score += 1
        score_text.text = f'Score: {score}'
        step_interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.006)
        spawn_food()
    else:
        body_to_check = snake[:-1]
        if new_head in body_to_check:
            game_over()
            return
        snake = [new_head] + snake[:-1]

    update_snake_entities()


def on_key_down(key):
    global direction
    if key == 'r':
        reset()
        return
    if not alive:
        return
    key_map = {
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
    }
    d = key_map.get(key)
    if d is None:
        return
    if (d[0], d[1]) == (-direction[0], -direction[1]):
        return
    if (d[0], d[1]) == direction:
        return
    direction = d


def update(dt):
    global step_timer
    if food_entity is not None:
        food_entity.rotation_y += dt * 3
        food_entity.y = 0.5 + abs(__import__('math').sin(__import__('time').time() * 4)) * 0.15
    if not alive:
        return
    step_timer += dt
    if step_timer >= step_interval:
        step_timer = 0.0
        move()


reset()
app.run()
