import random
from ursina import *

GRID_SIZE = 20
CELL_OFFSET = 9.5

app = Ursina()

snake = []
snake_entities = []
food_pos = (0, 0)
direction = (1, 0)
pending_direction = None
score = 0
move_interval = 0.25
move_timer = 0.0
game_over = False

def grid_to_world(pos):
    return (pos[0] - CELL_OFFSET, 0.5, pos[1] - CELL_OFFSET)

# Floor
Entity(model='cube', position=(0, -0.35, 0), scale=(22, 0.5, 22), color=color.dark_gray)

# Checkerboard tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = color.rgb(50, 95, 50) if (x + z) % 2 == 0 else color.rgb(38, 74, 38)
        Entity(model='cube', position=(x - CELL_OFFSET, -0.1, z - CELL_OFFSET), scale=(0.98, 0.2, 0.98), color=tile_color)

# Walls
for pos, scale in [
    ((0, 0.75, -10.5), (22, 1.5, 1)),
    ((0, 0.75, 10.5), (22, 1.5, 1)),
    ((-10.5, 0.75, 0), (1, 1.5, 22)),
    ((10.5, 0.75, 0), (1, 1.5, 22)),
]:
    Entity(model='cube', position=pos, scale=scale, color=color.rgb(200, 120, 30))

camera.position = (0, 22, -14)
camera.look_at((0, 0, 0))

score_text = Text(text='Score: 0', x=-0.85, y=0.45, scale=2)
game_over_text = Text(text='GAME OVER!', x=-0.5, y=0.1, scale=3, visible=False)

food_entity = Entity(model='cube', scale=1, color=color.red, position=(0, 0.5, 0))

def spawn_food():
    global food_pos
    while True:
        pos = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if pos not in snake:
            food_pos = pos
            break
    food_entity.position = grid_to_world(food_pos)
    food_entity.rotation = (0, 0, 0)

def reset_game():
    global snake, direction, pending_direction, score, move_interval, move_timer, game_over
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = None
    score = 0
    move_interval = 0.25
    move_timer = 0.0
    game_over = False
    for entity in snake_entities:
        destroy(entity)
    snake_entities.clear()
    for i, pos in enumerate(snake):
        entity = Entity(
            model='cube',
            position=grid_to_world(pos),
            scale=1,
            color=color.rgb(0, 255, 0) if i == 0 else color.rgb(110, 255, 110)
        )
        snake_entities.append(entity)
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()

def step_snake():
    global direction, pending_direction, score, move_interval, game_over
    if game_over:
        return

    if pending_direction is not None:
        if pending_direction != (-direction[0], -direction[1]) and pending_direction != direction:
            direction = pending_direction
        pending_direction = None

    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over = True
        game_over_text.text = f'GAME OVER!\nScore: {score}\nPress R to restart'
        game_over_text.visible = True
        return

    will_eat = (new_head == food_pos)
    body_to_check = snake if will_eat else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = f'GAME OVER!\nScore: {score}\nPress R to restart'
        game_over_text.visible = True
        return

    snake.insert(0, new_head)

    if will_eat:
        score += 1
        move_interval = max(0.08, 0.25 - score * 0.01)
        score_text.text = f'Score: {score}'
        spawn_food()
        new_entity = Entity(model='cube', position=grid_to_world(new_head), scale=1, color=color.rgb(110, 255, 110))
        snake_entities.append(new_entity)
    else:
        snake.pop()

    for entity, pos in zip(snake_entities, snake):
        entity.position = grid_to_world(pos)

def update():
    global move_timer
    food_entity.rotation_y += time.dt * 90
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step_snake()

def input(key):
    global pending_direction
    k = key.lower() if isinstance(key, str) else key
    if k == 'r':
        reset_game()
        return
    if game_over:
        return
    if k == 'up' or k == 'w':
        pending_direction = (0, 1)
    elif k == 'down' or k == 's':
        pending_direction = (0, -1)
    elif k == 'left' or k == 'a':
        pending_direction = (-1, 0)
    elif k == 'right' or k == 'd':
        pending_direction = (1, 0)

reset_game()
app.run()
