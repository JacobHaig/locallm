from ursina import Ursina, Entity, Text, color, camera, time, destroy

app = Ursina()

GRID = 20
HALF = GRID / 2
INITIAL_STEP = 0.18
MIN_STEP = 0.06

board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, y=-0.5)

score_text = Text(text='Score: 0', position=(-9, 1.5, -10.5), scale=2, color=color.white)
game_over_text = Text(text='Game Over - press R', position=(0, 2, 0), scale=4, color=color.red, visible=False)

camera.position = (0, 20, -14)

snake = []
snake_entities = []
food = Entity(model='cube', color=color.red, scale=0.9, y=0.5)
direction = (1, 0)
pending_direction = (1, 0)
score = 0
alive = True
step_time = INITIAL_STEP
step_timer = 0.0


def cell_pos(x, z):
    return (x - HALF + 0.5, 0.5, z - HALF + 0.5)


def free_cells():
    occupied = set(snake)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]


def spawn_food():
    cells = free_cells()
    if not cells:
        return False
    import random
    fx, fz = random.choice(cells)
    food.position = cell_pos(fx, fz)
    food.visible = True
    return True


def reset():
    global snake, snake_entities, direction, pending_direction, score, alive, step_time, step_timer
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(9, 9), (8, 9), (7, 9)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    alive = True
    step_time = INITIAL_STEP
    step_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()


def sync_snake_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=0.9, y=0.5)
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, (x, z) in enumerate(snake):
        e = snake_entities[i]
        e.position = cell_pos(x, z)
        e.color = color.lime if i == 0 else color.green


def do_step():
    global snake, direction, score, alive, step_time
    if pending_direction != (-direction[0], -direction[1]):
        direction = pending_direction

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        alive = False
        game_over_text.text = 'Game Over - press R'
        game_over_text.visible = True
        return

    body_without_tail = snake[:-1] if len(snake) > 1 else []
    if (nx, nz) in body_without_tail:
        alive = False
        game_over_text.text = 'Game Over - press R'
        game_over_text.visible = True
        return

    food_pos = (round(food.position.x + HALF - 0.5), round(food.position.z + HALF - 0.5))
    eating = (nx, nz) == food_pos

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(MIN_STEP, step_time - 0.012)
        if not spawn_food():
            alive = False
            game_over_text.text = 'Board Full! - press R'
            game_over_text.visible = True
            return
    else:
        snake.pop()

    sync_snake_entities()


def input(key):
    global pending_direction
    if key == 'r':
        reset()
        return
    if not alive:
        return
    if key in ('up', 'w'):
        pending_direction = (0, 1)
    elif key in ('down', 's'):
        pending_direction = (0, -1)
    elif key in ('left', 'a'):
        pending_direction = (-1, 0)
    elif key in ('right', 'd'):
        pending_direction = (1, 0)


def update():
    global step_timer
    if not alive:
        return
    step_timer += time.dt
    if step_timer >= step_time:
        step_timer = 0.0
        do_step()


reset()
sync_snake_entities()
app.run()
