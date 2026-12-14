from ursina import *
import random

GRID = 20
START_SPEED = 0.18
MIN_SPEED = 0.06
SPEED_STEP = 0.004

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -20)
camera.rotation = (48, 0, 0)

Direction = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

# --- Board ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(60, 60, 60),
               double_sided=True, y=0)

for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='plane', scale=(1, 1, 1),
                   position=(i - 9.5, 0.01, j - 9.5),
                   color=color.rgb(70, 70, 70), double_sided=True)

wall_color = color.rgb(120, 120, 130)
h = GRID + 2
Entity(model='cube', scale=(h, 1, 1), position=(0, 0.5, (GRID + 1) / 2), color=wall_color)
Entity(model='cube', scale=(h, 1, 1), position=(0, 0.5, -(GRID + 1) / 2), color=wall_color)
Entity(model='cube', scale=(1, 1, h), position=((GRID + 1) / 2, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, h), position=(-(GRID + 1) / 2, 0.5, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)

# --- Game state ---
snake_cells = []
snake_entities = []
food = None
food_entity = None
direction = 'right'
pending_direction = 'right'
score = 0
interval = START_SPEED
timer = 0.0
alive = True


def cell_pos(cell):
    return (cell[0] - 9.5, 0.5, cell[1] - 9.5)


def spawn_food():
    global food, food_entity
    free = [(i, j) for i in range(GRID) for j in range(GRID)
            if (i, j) not in snake_cells and (i, j) != food]
    if not free:
        return
    food = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=(food[0] - 9.5, 0.5, food[1] - 9.5),
                         color=color.rgb(220, 50, 50))


def reset_game():
    global snake_cells, snake_entities, direction, pending_direction
    global score, interval, timer, alive, food, food_entity

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start = (GRID // 2, GRID // 2)
    snake_cells = [(start[0] - 1, start[1]), start]
    for idx, cell in enumerate(snake_cells):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=cell_pos(cell),
                   color=color.green if idx == len(snake_cells) - 1
                   else color.rgb(30, 150, 60))
        snake_entities.append(e)

    direction = 'right'
    pending_direction = 'right'
    score = 0
    interval = START_SPEED
    timer = 0.0
    alive = True
    food = None
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def game_over():
    global alive
    alive = False
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def step():
    global direction, pending_direction, score, interval, food

    direction = pending_direction
    dx, dy = Direction[direction]
    head = snake_cells[-1]
    nx, ny = head[0] + dx, head[1] + dy

    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID or (nx, ny) in snake_cells:
        game_over()
        return

    new_head_cell = (nx, ny)
    ate = (new_head_cell == food)

    if snake_entities[0]:
        snake_entities[0].color = color.rgb(30, 150, 60)

    snake_cells.append(new_head_cell)
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95), position=cell_pos(new_head_cell),
               color=color.green)
    snake_entities.append(e)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(MIN_SPEED, interval - SPEED_STEP)
        spawn_food()
    else:
        snake_cells.pop(0)
        old = snake_entities.pop(0)
        destroy(old)


def update():
    global timer
    if not alive:
        return
    timer += time.dt
    if timer >= interval:
        timer = 0.0
        step()


def input(key):
    global pending_direction
    if not alive:
        if key == 'r':
            reset_game()
        return

    if key in ('up arrow', 'w') and direction != 'down':
        pending_direction = 'up'
    elif key in ('down arrow', 's') and direction != 'up':
        pending_direction = 'down'
    elif key in ('left arrow', 'a') and direction != 'right':
        pending_direction = 'left'
    elif key in ('right arrow', 'd') and direction != 'left':
        pending_direction = 'right'


reset_game()
app.run()
