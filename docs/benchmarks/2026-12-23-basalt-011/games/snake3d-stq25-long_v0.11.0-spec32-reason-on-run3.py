from ursina import *
import random

GRID = 20


def cell_to_world(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.gray.dark

# camera looking down at an angle at the board center
camera.position = (0, 19, -14)
camera.rotation_x = 42

DirectionalLight(y=30, shadows=True)

# environment
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.dark_green)

wall_color = color.gray.dark
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white)
over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red)

snake_entities = []
snake_cells = []
direction = Vec2(1, 0)
next_direction = Vec2(1, 0)
food = None
food_cell = None
score = 0
alive = False
step_interval = 0.25
last_step = 0.0


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food, food_cell
    if food:
        destroy(food)
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:  # snake fills the whole board - you win
        over_text.text = 'YOU WIN! press R'
        alive = False
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=cell_to_world(*food_cell), color=color.red)


def reset_game():
    global direction, next_direction, score, alive, step_interval, last_step, food, food_cell
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    if food:
        destroy(food)
        food = None
    snake_cells[:] = [(10, 10), (9, 10), (8, 10)]
    for i, (cx, cz) in enumerate(snake_cells):
        e = Entity(model='cube', scale=0.95, position=cell_to_world(cx, cz), color=color.green)
        snake_entities.append(e)
    snake_entities[0].color = color.lime
    direction = Vec2(1, 0)
    next_direction = Vec2(1, 0)
    score = 0
    alive = True
    step_interval = 0.25
    last_step = time.time()
    over_text.text = ''
    update_score()
    spawn_food()


def game_over():
    global alive
    alive = False
    over_text.text = 'GAME OVER - press R to restart'


def step():
    global direction, next_direction, score, step_interval
    hx, hz = snake_cells[0]
    dx, dz = int(round(next_direction.x)), int(round(next_direction.y))
    direction = next_direction
    nx, nz = hx + dx, hz + dz

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return

    eating = (nx, nz) == food_cell
    # the tail cell moves away this step, so it is not an obstacle unless we grow
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if (nx, nz) in body_to_check:
        game_over()
        return

    snake_cells.insert(0, (nx, nz))
    head = Entity(model='cube', scale=0.95, position=cell_to_world(nx, nz), color=color.lime)
    snake_entities.insert(0, head)

    if eating:
        score += 1
        update_score()
        spawn_food()
        step_interval = max(0.07, step_interval - 0.004)  # speed increases gradually
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())

    for i, e in enumerate(snake_entities):
        e.color = color.lime if i == 0 else color.green


def update():
    global last_step
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.6 + abs(sin(time.time() * 4)) * 0.25
    if alive and time.time() - last_step >= step_interval:
        last_step = time.time()
        step()


def input(key):
    global next_direction
    dirs = {
        'up arrow': Vec2(0, 1), 'w': Vec2(0, 1),
        'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
        'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
        'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
    }
    if key in dirs:
        nd = dirs[key]
        # forbid reversing directly into yourself
        if nd.x + direction.x != 0 or nd.y + direction.y != 0:
            next_direction = nd
    if key == 'r':
        reset_game()


reset_game()
app.run()
