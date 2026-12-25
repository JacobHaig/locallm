from ursina import Ursina, Entity, text
import random

GRID = 20
START_TICK = 0.15
MIN_TICK = 0.05
SPEED_UP = 0.005

engine = Ursina()

snake = []
snake_entities = []
direction = (1, 0)
desired_direction = (1, 0)
score = 0
tick_interval = START_TICK
timer = 0.0
game_over = False
food = None
food_pos = None

score_text = text('Score: 0', color=(1, 1, 1), position=(0, 3, 0), scale=1)
game_over_text = text('GAME OVER', color=(1, 0, 0), position=(0, 2, 0), visible=False, scale=2)

board = Entity('plane', scale=(GRID, 1, GRID), position=(0, 0, 0), color=(0.2, 0.2, 0.2))
for i in range(GRID + 1):
    Entity('plane', scale=(0.05, 0.01, GRID), position=(i - 10, 0.01, 0), color=(0.35, 0.35, 0.35))
    Entity('plane', scale=(GRID, 0.01, 0.05), position=(0, 0.01, i - 10), color=(0.35, 0.35, 0.35))

food = Entity('cube', scale=0.9, position=(0, 0.5, 0), color=(1, 0, 0))

camera.position = (0, 10, 12)
camera.look_at((0, 0, 0))


def world(pos):
    x, z = pos
    return (x - 10, 0.5, z - 10)


def respawn_food():
    global food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        food.visible = False
        food_pos = None
        game_over = True
        game_over_text.visible = True
        return
    food_pos = random.choice(free)
    food.position = world(food_pos)
    food.visible = True


def reset():
    global snake, snake_entities, direction, desired_direction, score, tick_interval, timer, game_over, food_pos

    for e in snake_entities:
        e.destroy()

    snake = [(10, 10)]
    snake_entities = [Entity('cube', scale=0.9, position=world(snake[0]), color=(0, 1, 1))]

    direction = (1, 0)
    desired_direction = (1, 0)
    score = 0
    tick_interval = START_TICK
    timer = 0.0
    game_over = False

    score_text.text = f'Score: {score}'
    game_over_text.visible = False

    respawn_food()


def step():
    global direction, desired_direction, score, tick_interval, game_over

    direction = desired_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        game_over_text.visible = True
        return

    ate = (new_head == food_pos)

    if ate:
        if new_head in snake:
            game_over = True
            game_over_text.visible = True
            return
    else:
        if new_head in snake[:-1]:
            game_over = True
            game_over_text.visible = True
            return

    snake.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        tick_interval = max(MIN_TICK, tick_interval - SPEED_UP)
        respawn_food()
    else:
        snake.pop()

    while len(snake_entities) < len(snake):
        snake_entities.append(Entity('cube', scale=0.9, position=world(snake[-1]), color=(0, 1, 1)))
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()

    for i, pos in enumerate(snake):
        snake_entities[i].position = world(pos)


def update(delta, time):
    global timer, desired_direction, game_over

    if game_over:
        if engine.input.pressed('r'):
            reset()
        return

    if engine.input.pressed('up') or engine.input.pressed('w'):
        if direction != (0, 1):
            desired_direction = (0, -1)
    if engine.input.pressed('down') or engine.input.pressed('s'):
        if direction != (0, -1):
            desired_direction = (0, 1)
    if engine.input.pressed('left') or engine.input.pressed('a'):
        if direction != (1, 0):
            desired_direction = (-1, 0)
    if engine.input.pressed('right') or engine.input.pressed('d'):
        if direction != (-1, 0):
            desired_direction = (1, 0)

    timer += delta
    if timer >= tick_interval:
        timer -= tick_interval
        step()


reset()
engine.update = update
