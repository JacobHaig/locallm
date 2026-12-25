from ursina import Ursina, Entity, Text, color
import random

app = Ursina()

N = 20
CELL = 1.0
HALF = (N - 1) / 2.0

app.window.title = "Snake"
app.window.borderless = False

camera.position = (0, 22, -16)
camera.look_at(0, 0, 2)

board = Entity(model='plane', scale=(N, N), color=color.dark_gray, position=(0, 0, 0))

# Border
border_color = color.light_gray
Entity(model='cube', scale=(N + 0.6, 0.6, 0.4), position=(0, 0.3, HALF + 0.7), color=border_color)
Entity(model='cube', scale=(N + 0.6, 0.6, 0.4), position=(0, 0.3, -HALF - 0.7), color=border_color)
Entity(model='cube', scale=(0.4, 0.6, N + 0.6), position=(HALF + 0.7, 0.3, 0), color=border_color)
Entity(model='cube', scale=(0.4, 0.6, N + 0.6), position=(-HALF - 0.7, 0.3, 0), color=border_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, origin=(0, 0), color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.05), scale=3, origin=(0, 0), color=color.red)
game_over_text.enabled = False

snake_cells = []
snake_entities = []
food = None
food_cell = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
step_time = 0.18
move_timer = 0.0
game_over = False


def cell_to_world(cell):
    i, j = cell
    return (i - HALF, 0.5, j - HALF)


def spawn_food():
    global food, food_cell
    occupied = set(snake_cells)
    free = [(i, j) for i in range(N) for j in range(N) if (i, j) not in occupied]
    food_cell = random.choice(free)
    if food is not None:
        food.destroy()
    x, y, z = cell_to_world(food_cell)
    food = Entity(model='cube', color=color.red, scale=0.8, position=(x, y, z))


def make_snake_entity(cell, is_head):
    x, y, z = cell_to_world(cell)
    e = Entity(model='cube', color=color.lime if is_head else color.green, scale=0.9, position=(x, y, z))
    return e


def reset_game():
    global snake_cells, snake_entities, food, food_cell, direction, pending_direction
    global score, step_time, move_timer, game_over

    for e in snake_entities:
        e.destroy()
    snake_entities = []
    if food is not None:
        food.destroy()
        food = None

    snake_cells = [(9, 9), (8, 9), (7, 9)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    step_time = 0.18
    move_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'

    for idx, cell in enumerate(snake_cells):
        snake_entities.append(make_snake_entity(cell, idx == 0))

    spawn_food()


def set_direction(dx, dz):
    global pending_direction
    if game_over:
        return
    if len(snake_cells) > 1 and (dx, dz) == (-direction[0], -direction[1]):
        return
    pending_direction = (dx, dz)


def step():
    global snake_cells, snake_entities, direction, score, step_time, game_over

    direction = pending_direction
    head = snake_cells[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= N or new_head[1] < 0 or new_head[1] >= N:
        game_over = True
        game_over_text.enabled = True
        return

    if new_head in snake_cells:
        game_over = True
        game_over_text.enabled = True
        return

    ate = (new_head == food_cell)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.06, step_time - 0.01)
        new_cells = [new_head] + snake_cells
        snake_entities.append(make_snake_entity(new_head, True))
        spawn_food()
    else:
        new_cells = [new_head] + snake_cells[:-1]
        snake_entities.pop()
        snake_entities.insert(0, make_snake_entity(new_head, True))

    snake_cells = new_cells

    for idx, cell in enumerate(snake_cells):
        x, y, z = cell_to_world(cell)
        snake_entities[idx].position = (x, y, z)
        snake_entities[idx].color = color.lime if idx == 0 else color.green


def input(key):
    if key in ('up', 'w'):
        set_direction(0, 1)
    elif key in ('down', 's'):
        set_direction(0, -1)
    elif key in ('left', 'a'):
        set_direction(-1, 0)
    elif key in ('right', 'd'):
        set_direction(1, 0)
    elif key == 'r':
        reset_game()


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= step_time:
        move_timer = 0.0
        step()


reset_game()
app.run()
