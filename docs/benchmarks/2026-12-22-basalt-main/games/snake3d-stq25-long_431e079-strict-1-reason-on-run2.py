from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.22
MIN_INTERVAL = 0.09
SPEEDUP = 0.006

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (0, 22, -16)
camera.rotation = (52, 0, 0)
camera.fov = 60

# board
Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0), color=color.hex('#2b2b2b'))
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='line3D', points=[(p, 0, -GRID / 2), (p, 0, GRID / 2)],
           color=color.gray(0.35), scale=0.04)
    Entity(model='line3D', points=[(-GRID / 2, 0, p), (GRID / 2, 0, p)],
           color=color.gray(0.35), scale=0.04)

score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=2.5, color=color.red)

snake_cells = []
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food = None
food_cell = None
score = 0
alive = True
move_timer = 0.0
step_interval = BASE_INTERVAL


def cell_to_world(x, z):
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def add_segment(cell):
    is_head = len(snake_cells) == 0
    e = Entity(model='cube', scale=0.9, position=cell_to_world(*cell),
              color=color.lime.green if is_head else color.green, tag='snake')
    snake_entities.append(e)
    snake_cells.append(tuple(cell))


def spawn_food():
    global food, food_cell
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        alive = False
        game_over_text.text = 'YOU WIN! Press R to restart'
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.9, position=cell_to_world(*food_cell),
                 color=color.red, tag='food')


def update_score_text():
    score_text.text = f'Score: {score}    Speed: {1.0 / step_interval:.1f} cells/s'


def new_game():
    global direction, pending_direction, score, alive, step_interval, move_timer
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
    snake_cells.clear()
    snake_entities.clear()
    start = GRID // 2
    for i in range(3):
        add_segment((start - i, start))
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    alive = True
    step_interval = BASE_INTERVAL
    move_timer = 0.0
    game_over_text.text = ''
    spawn_food()
    update_score_text()


def die():
    global alive
    alive = False
    game_over_text.text = 'GAME OVER\npress R to restart'


def step():
    global direction, score, step_interval, food
    direction = pending_direction
    hx, hz = snake_cells[-1]
    nx, nz = hx + direction[0], hz + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        die()
        return

    eating = (food_cell is not None and (nx, nz) == food_cell)
    body = snake_cells if eating else snake_cells[:-1]
    if (nx, nz) in body:
        die()
        return

    snake_entities[-1].position = cell_to_world(nx, nz)
    snake_cells.append((nx, nz))

    if eating:
        score += 1
        step_interval = max(MIN_INTERVAL, step_interval - SPEEDUP)
        if food:
            destroy(food)
        food = None
        food_cell = None
        update_score_text()
        spawn_food()
    else:
        old = snake_entities.pop(0)
        snake_cells.pop(0)
        destroy(old)


def input(key):
    global pending_direction
    if key in ('up arrow', 'w'):
        pending_direction = (0, 1)
    elif key in ('down arrow', 's'):
        pending_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        pending_direction = (1, 0)
    elif key == 'r':
        new_game()


def update():
    if not alive:
        return
    move_timer += time.dt
    if move_timer >= step_interval:
        move_timer = 0.0
        step()
    if food:
        food.rotation.y += time.dt * 90
        food.rotation.x += time.dt * 45


new_game()
app.run()
