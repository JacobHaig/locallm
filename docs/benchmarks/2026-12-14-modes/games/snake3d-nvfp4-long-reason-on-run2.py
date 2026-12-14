from ursina import *
import random
from math import sin

GRID = 20
HALF = GRID / 2

app = Ursina()
window.title = '3D Snake'
window.color = color(15, 15, 25)

# Camera looking down at an angle
camera.position = (0, 20, -16)
camera.rotation = (52, 0, 0)

# Board
Entity(model='plane', scale=(GRID, 1, GRID), y=-0.5,
       color=color(45, 50, 60), texture='white_cube', texture_scale=(GRID, GRID))

# Border walls (visual)
Entity(model='cube', scale=(GRID + 2, 0.6, 1), y=0, z= HALF + 0.5, color=color(70, 70, 95))
Entity(model='cube', scale=(GRID + 2, 0.6, 1), y=0, z=-HALF - 0.5, color=color(70, 70, 95))
Entity(model='cube', scale=(1, 0.6, GRID + 2), y=0, x= HALF + 0.5, color=color(70, 70, 95))
Entity(model='cube', scale=(1, 0.6, GRID + 2), y=0, x=-HALF - 0.5, color=color(70, 70, 95))

# UI
score_text = Text('', parent=camera, position=(-0.85, 0.42, 1), scale=1.4, color=color.white)
message_text = Text('', parent=camera, position=(-0.28, 0, 1), scale=1.6, color=color.orange)

# Game state
score = 0
speed = 0.25
move_timer = 0.0
game_over = False
direction = (0, 1)
pending = (0, 1)
snake_cells = []
snake_entities = []
food = None
food_cell = None


def cell_to_world(c):
    return Vec3(c[0] - HALF + 0.5, 0, c[1] - HALF + 0.5)


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.7, position=cell_to_world(food_cell), color=color.red)


def reset_game():
    global score, speed, move_timer, game_over, direction, pending, food, food_cell
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake_cells.clear()
    if food:
        destroy(food)
        food = None
    score = 0
    speed = 0.25
    move_timer = 0.0
    game_over = False
    direction = (0, 1)
    pending = (0, 1)
    for c in [(10, 10), (9, 10), (8, 10)]:
        snake_cells.append(c)
        snake_entities.append(
            Entity(model='cube', scale=(0.92, 0.92, 0.92),
                   position=cell_to_world(c), color=color.lime))
    spawn_food()
    message_text.text = ''
    update_score()


def get_input():
    global pending
    new = None
    if held_keys['up arrow'] or held_keys['w']:
        new = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        new = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        new = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new = (1, 0)
    if new and (new[0] != -direction[0] or new[1] != -direction[1]):
        pending = new


def step():
    global direction, pending, score, speed, game_over, food, food_cell
    direction = pending
    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    eating = (nx, nz) == food_cell
    # tail moves away unless we eat, so it's safe to move into it
    body = snake_cells if eating else snake_cells[:-1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in body:
        game_over = True
        message_text.text = 'GAME OVER\nPress R to restart'
        for e in snake_entities:
            e.color = color.red
        return

    snake_cells.insert(0, (nx, nz))
    if eating:
        score += 1
        speed = max(0.08, speed - 0.008)
        snake_entities.insert(0, Entity(model='cube', scale=(0.92, 0.92, 0.92)))
        destroy(food)
        spawn_food()
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())

    for i, (e, c) in enumerate(zip(snake_entities, snake_cells)):
        e.position = cell_to_world(c)
        e.color = color.lime if i == 0 else color.green

    update_score()


def update():
    global move_timer, game_over

    if game_over:
        if held_keys['r']:
            reset_game()
        return

    get_input()

    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0.0
        step()

    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.15 + abs(sin(time.time() * 3)) * 0.2


reset_game()
app.run()
