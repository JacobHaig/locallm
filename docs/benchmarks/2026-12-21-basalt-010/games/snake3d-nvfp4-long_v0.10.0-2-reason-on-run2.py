from ursina import *
import random

GRID_SIZE = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 22, 32)

camera.position = (0, 26, -22)
camera.look_at(Vec3(0, 0, 0))

# Board and walls
floor = Entity(model='cube', color=color.rgb(38, 62, 46),
               scale=(GRID_SIZE, 0.5, GRID_SIZE), position=(0, -0.25, 0))
wall_color = color.rgb(130, 100, 70)
half = GRID_SIZE / 2
for pos, sc in [((0, 0.5, -half - 0.5), (GRID_SIZE + 2, 1, 1)),
                ((0, 0.5, half + 0.5),  (GRID_SIZE + 2, 1, 1)),
                ((-half - 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
                (( half + 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2))]:
    Entity(model='cube', color=wall_color, position=pos, scale=sc)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
hint_text = Text(text='Steer: Arrow Keys / WASD\nR to restart',
                 position=(-0.85, -0.42), scale=1.1, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='', position=(0, 0.05), scale=2.4, color=color.rgb(255, 80, 80),
                      origin=(0, 0), enabled=False)

head_color = color.rgb(60, 220, 90)
body_color = color.rgb(30, 160, 70)
food_color = color.rgb(240, 60, 60)

def cell_pos(cell):
    x, z = cell
    return Vec3(x - half + 0.5, 0.5, z - half + 0.5)

# Game state
snake_cells = []
snake_entities = []
direction = (0, 1)
food = None
score = 0
game_over = False
step_timer = 0.0

def spawn_food():
    global food
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in snake_cells]
    if not free:
        end_game()
        return
    cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=food_color)
    food.position = cell_pos(cell)
    food.cell = cell

def add_segment(at_head):
    e = Entity(model='cube', scale=0.95, color=body_color if not at_head else head_color)
    snake_entities.append(e)
    return e

def reset_game():
    global snake_cells, snake_entities, direction, food, score, game_over, step_timer
    global game_over_text, score_text
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_cells = []
    start = (GRID_SIZE // 2, GRID_SIZE // 2)
    for i, dz in enumerate((2, 1, 0)):
        cell = (start[0], start[1] - dz)
        snake_cells.append(cell)
        e = add_segment(i == 0)
        e.position = cell_pos(cell)
    direction = (0, 1)
    score = 0
    game_over = False
    step_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    if food is not None:
        destroy(food)
        food = None
    spawn_food()

def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True

def step_interval():
    return max(0.07, 0.22 - score * 0.006)

def get_input_direction():
    if held_keys['w'] or held_keys['up arrow']:
        return (0, 1)
    if held_keys['s'] or held_keys['down arrow']:
        return (0, -1)
    if held_keys['a'] or held_keys['left arrow']:
        return (-1, 0)
    if held_keys['d'] or held_keys['right arrow']:
        return (1, 0)
    return None

def do_step():
    global direction, score, snake_cells
    wanted = get_input_direction()
    if wanted is not None:
        dx, dz = wanted
        if not (dx == -direction[0] and dz == -direction[1]):
            direction = wanted
    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]
    # wall collision
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return
    new_cell = (nx, nz)
    eats = (food is not None and new_cell == food.cell)
    body_to_check = snake_cells if eats else snake_cells[:-1]
    if new_cell in body_to_check:
        end_game()
        return
    # move
    snake_cells.insert(0, new_cell)
    head = add_segment(True)
    head.color = head_color
    head.position = cell_pos(new_cell)
    for i, e in enumerate(snake_entities):
        e.color = head_color if i == 0 else body_color
        e.position = cell_pos(snake_cells[i])
    if len(snake_entities) > len(snake_cells):
        destroy(snake_entities.pop())
    if eats:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()

def update():
    global step_timer
    if game_over:
        if held_keys['r']:
            reset_game()
        return
    step_timer += time.dt
    interval = step_interval()
    while step_timer >= interval and not game_over:
        step_timer -= interval
        do_step()

reset_game()
app.run()
