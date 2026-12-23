from ursina import *
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
START_SPEED = 5.0        # moves per second
MAX_SPEED = 13.0
SPEED_GAIN = 0.15        # speed increase per food eaten

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# ---------------- Camera ----------------
camera.position = (0, 22, -17)
camera.rotation = (48, 0, 0)

# ---------------- Board ----------------
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE),
       position=(0, -0.02, 0), color=color.dark_gray)

# grid lines
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
           position=(0, 0.01, offset), color=color.gray)
    Entity(model='cube', scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
           position=(offset, 0.01, 0), color=color.gray)

# walls
wall_color = color.dark_olive
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, 1, 0.5),
       position=(0, 0.5, half + 0.25), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, 1, 0.5),
       position=(0, 0.5, -half - 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID_SIZE * CELL_SIZE + 1),
       position=(half + 0.25, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID_SIZE * CELL_SIZE + 1),
       position=(-half - 0.25, 0.5, 0), color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.white)
game_over_text = Text(text='', origin=(-0.5, 0.5), position=center,
                      scale=2.5, color=color.red, enabled=False)

# ---------------- Game state ----------------
snake_cells = []
snake_entities = []
direction = (1, 0)
next_direction = None
food_cell = None
food_entity = None
score = 0
speed = START_SPEED
move_timer = 0.0
game_over = False


def cell_to_world(cell):
    x = (cell[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (cell[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def spawn_food():
    global food_cell, food_entity
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in snake_cells]
    if not free:
        end_game('YOU WIN!\npress R to restart')
        return
    food_cell = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=CELL_SIZE * 0.9,
                         position=cell_to_world(food_cell), color=color.red)


def end_game(message):
    global game_over
    game_over = True
    game_over_text.text = message + '\n\npress R to restart'
    game_over_text.enabled = True


def reset_game():
    global snake_cells, snake_entities, direction, next_direction
    global score, speed, move_timer, game_over
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    start = GRID_SIZE // 2
    snake_cells = [(start, start), (start - 1, start), (start - 2, start)]
    snake_entities = [
        Entity(model='cube', scale=CELL_SIZE, position=cell_to_world(c),
               color=color.green if i else color.lime)
        for i, c in enumerate(snake_cells)
    ]
    direction = (1, 0)
    next_direction = None
    score = 0
    speed = START_SPEED
    move_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    score_text.text = f'Score: {score}'
    spawn_food()


def step():
    global direction, next_direction, snake_cells, snake_entities
    global score, speed, game_over

    if next_direction is not None:
        direction = next_direction
        next_direction = None

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]
    eats = (nx, nz) == food_cell
    tail = snake_cells[-1]

    hits_wall = not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE)
    hits_self = (nx, nz) in snake_cells and not (not eats and (nx, nz) == tail)

    if hits_wall or hits_self:
        end_game('GAME OVER')
        return

    snake_cells.insert(0, (nx, nz))
    snake_entities[0].position = cell_to_world((nx, nz))

    if eats:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, speed + SPEED_GAIN)
        new_seg = Entity(model='cube', scale=CELL_SIZE,
                         position=cell_to_world(snake_cells[-1]), color=color.green)
        snake_entities.append(new_seg)
        spawn_food()
    else:
        destroyed = snake_entities.pop()
        destroy(destroyed)
        snake_cells.pop()


def update(dt):
    global move_timer
    if game_over:
        return
    if food_entity is not None:
        food_entity.rotation_y += dt * 90
    move_timer += dt
    if move_timer >= 1.0 / speed:
        move_timer = 0.0
        step()


def input(key):
    global next_direction
    dirs = {
        'up arrow': (0, 1), 'down arrow': (0, -1),
        'left arrow': (-1, 0), 'right arrow': (1, 0),
        'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0),
    }
    if key in dirs and not game_over:
        new = dirs[key]
        # ignore direct reversal
        if not (new[0] == -direction[0] and new[1] == -direction[1]):
            next_direction = new
    if key == 'r':
        reset_game()


reset_game()
app.run()
