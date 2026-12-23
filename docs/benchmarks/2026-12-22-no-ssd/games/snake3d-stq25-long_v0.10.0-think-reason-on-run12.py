import random
from ursina import *

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

GRID = 20

DirectionalLight()

# --- Camera looking down at an angle ---
camera.position = (0, 24, -18)
camera.rotation = (52, 0, 0)

# --- Board ---
board = Entity(model='quad', texture_scale=(GRID, GRID), scale=(GRID, GRID),
               rotation=(90, 0, 0), color=color.dark_gray)

# --- Walls ---
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.25), scale=(GRID + 1, 1, 0.5), color=color.gray)
Entity(model='cube', position=(0, 0.5,  GRID / 2 + 0.25), scale=(GRID + 1, 1, 0.5), color=color.gray)
Entity(model='cube', position=(-GRID / 2 - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=color.gray)
Entity(model='cube', position=( GRID / 2 + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=color.gray)

# --- HUD ---
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.4, color=color.white)
over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2, color=color.red)

# --- Game state ---
snake = []          # list of (cell Vec2, entity), index 0 = head
direction = Vec2(1, 0)
pending = Vec2(1, 0)
food = None
food_cell = None
score = 0
game_over = False


def cell_pos(c):
    return Vec3(c.x - GRID / 2 + 0.5, 0.5, c.z - GRID / 2 + 0.5)


def spawn_food():
    global food, food_cell
    cells = [c for c, _ in snake]
    free = [Vec2(x, z) for x in range(GRID) for z in range(GRID) if Vec2(x, z) not in cells]
    if not free:
        game_over = True
        over_text.text = 'YOU WIN!\nPress R to restart'
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.9, color=color.red, position=cell_pos(food_cell))


def reset():
    global snake, direction, pending, food, food_cell, score, game_over
    for _, ent in snake:
        destroy(ent)
    if food:
        destroy(food)
    snake = []
    food = None
    food_cell = None
    direction = Vec2(1, 0)
    pending = Vec2(1, 0)
    score = 0
    game_over = False
    over_text.text = ''
    score_text.text = 'Score: 0'
    start = Vec2(GRID // 2, GRID // 2)
    for dx in range(3):
        c = start - Vec2(dx, 0)
        snake.append((c, Entity(model='cube', scale=0.9,
                                position=cell_pos(c), color=color.green)))
    spawn_food()
    invoke(step, 0.3)


def die():
    global game_over
    game_over = True
    over_text.text = 'GAME OVER\nPress R to restart'
    for _, ent in snake:
        ent.color = color.red


def step():
    global direction, pending, food, food_cell, score, game_over
    if game_over:
        return

    if pending != -direction:
        direction = pending

    new = snake[0][0] + direction
    eating = (new == food_cell)

    # wall collision
    if not (0 <= new.x < GRID and 0 <= new.z < GRID):
        die()
        return

    # self collision (tail cell will move away unless we grow)
    cells = [c for c, _ in snake]
    if new in (cells if eating else cells[:-1]):
        die()
        return

    # add new head
    snake.insert(0, (new, Entity(model='cube', scale=0.9,
                                 position=cell_pos(new), color=color.green)))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        food = None
        food_cell = None
        spawn_food()
    else:
        _, tail_ent = snake.pop()
        destroy(tail_ent)

    # speed increases gradually with score
    delay = max(0.07, 0.22 - score * 0.004)
    invoke(step, delay)


def input(key):
    global pending
    if key == 'r':
        reset()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        cand = Vec2(0, 1)
    elif key in ('down arrow', 's'):
        cand = Vec2(0, -1)
    elif key in ('left arrow', 'a'):
        cand = Vec2(-1, 0)
    elif key in ('right arrow', 'd'):
        cand = Vec2(1, 0)
    else:
        return
    if cand != -direction and cand != -pending:
        pending = cand


reset()
app.run()
