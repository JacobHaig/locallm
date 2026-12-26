from ursina import Ursina, Entity, Text, camera, window, time, color
import random

GRID = 20
CELL = 1.0
app = Ursina()
window.title = 'Snake'

camera.position = (0, -18, 16)
camera.fov = 40

board = Entity(model='cube', scale=(GRID, GRID, 0.5), color=color.dark_gray, position=(0, 0, -0.25))
camera.look_at(board)

score_text = Text(text='Score: 0', position=(0, -11.5, 1.5), scale=1.6, color=color.white)
game_over_text = Text(text='Game Over - press R', position=(0, 0, 3), scale=2.2, color=color.red, visible=False)

def cell_to_world(i, j):
    return (i - (GRID - 1) / 2, j - (GRID - 1) / 2, 0.4)

def free_cells(body, food=None):
    cells = []
    for i in range(GRID):
        for j in range(GRID):
            if (i, j) not in body:
                cells.append((i, j))
    return cells

def spawn_food():
    global food, food_entity
    cells = free_cells(body)
    food = random.choice(cells)
    if food_entity is None:
        food_entity = Entity(model='cube', color=color.red, scale=0.6, position=cell_to_world(*food))
    else:
        food_entity.position = cell_to_world(*food)

def make_snake_entity(cell):
    return Entity(model='cube', color=color.green, scale=0.8, position=cell_to_world(*cell))

def reset_game():
    global body, dir, score, step_time, timer, game_over, snake_entities, food, food_entity
    for ent in snake_entities:
        ent.destroy()
    if food_entity is not None:
        food_entity.destroy()
    body = [(9, 9), (8, 9), (7, 9)]
    dir = (1, 0)
    score = 0
    step_time = 0.28
    timer = 0.0
    game_over = False
    snake_entities = [make_snake_entity(cell) for cell in body]
    food = None
    food_entity = None
    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.visible = False

def step():
    global body, score, step_time, game_over, snake_entities, food, food_entity
    head = body[0]
    new_head = (head[0] + dir[0], head[1] + dir[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over = True
        game_over_text.visible = True
        return

    tail = body[-1]
    if new_head in body and new_head != tail:
        game_over = True
        game_over_text.visible = True
        return

    eating = new_head == food
    body.insert(0, new_head)

    if eating:
        score += 1
        step_time = max(0.07, 0.28 - score * 0.012)
        snake_entities.insert(0, make_snake_entity(new_head))
        spawn_food()
    else:
        body.pop()
        snake_entities.pop()

    for ent, cell in zip(snake_entities, body):
        ent.position = cell_to_world(*cell)

    score_text.text = f'Score: {score}'

def on_key_down(key):
    global dir, game_over
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    new_dir = None
    if key in ('up', 'w'):
        new_dir = (0, 1)
    elif key in ('down', 's'):
        new_dir = (0, -1)
    elif key in ('left', 'a'):
        new_dir = (-1, 0)
    elif key in ('right', 'd'):
        new_dir = (1, 0)
    if new_dir is not None and new_dir != (-dir[0], -dir[1]):
        dir = new_dir

def update():
    global timer, game_over
    if game_over:
        return
    timer += time.dt
    if timer >= step_time:
        timer = 0.0
        step()

reset_game()
app.run()
