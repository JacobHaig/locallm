from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
camera.position = (0, 24, -20)
camera.rotation = (52, 0, 0)

# --- board ---
board = Entity(model='plane', scale=(GRID, 1, GRID),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.from_hex('#23233a'), y=0)

def make_border(x, z, sx, sz):
    return Entity(model='cube', position=(x, 0.5, z), scale=(sx, 1, sz),
                  color=color.gray(0.4))

make_border(0,  GRID / 2 + 0.5, GRID + 2, 1)
make_border(0, -GRID / 2 - 0.5, GRID + 2, 1)
make_border( GRID / 2 + 0.5, 0, 1, GRID)
make_border(-GRID / 2 - 0.5, 0, 1, GRID)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.6, 0.42), scale=1.4,
                  color=color.white)
message_text = Text(text='', position=(0, 0), scale=2.2, origin=(0, 0),
                    color=color.red)

def cell_pos(x, y):
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)

# --- state ---
snake = []
cells = []
food = None
food_cell = None
direction = (1, 0)
pending_dir = (1, 0)
score = 0
game_over = False
delay = 0.18

def spawn_food():
    global food, food_cell
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food:
        food.position = cell_pos(*food_cell)
    else:
        food = Entity(model='cube', position=cell_pos(*food_cell),
                      scale=0.8, color=color.red)

def reset():
    global snake, cells, food, food_cell, direction, pending_dir
    global score, game_over, delay
    for e in snake:
        destroy(e)
    snake = []
    cells = []
    if food:
        destroy(food)
        food = None
    food_cell = None
    score = 0
    game_over = False
    delay = 0.18
    direction = (1, 0)
    pending_dir = (1, 0)
    message_text.text = ''
    score_text.text = 'Score: 0'
    start = GRID // 2
    for i in range(3):
        c = (start - i, start)
        cells.append(c)
        snake.append(Entity(model='cube', position=cell_pos(*c),
                            scale=0.9, color=color.lime if i == 0 else color.green))
    spawn_food()

def end_game():
    global game_over
    game_over = True
    message_text.text = 'GAME OVER - press R to restart'

def step():
    global direction, pending_dir, score, delay
    direction = pending_dir
    hx, hy = cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in cells[:-1]:
        end_game()
        return

    eating = (nx, ny) == food_cell
    if eating:
        # tail stays, add a new segment there
        cells.append(cells[-1])
        snake.append(Entity(model='cube', position=cell_pos(*cells[-1]),
                            scale=0.9, color=color.green))
        score += 1
        score_text.text = 'Score: %d' % score
        delay = max(0.06, 0.18 - 0.005 * score)
        spawn_food()
        if game_over:
            return
    else:
        tail = snake.pop()
        cells.pop()
        tail.position = cell_pos(nx, ny)
        snake.append(tail)

    cells.insert(0, (nx, ny))

def game_loop():
    if not game_over:
        step()
        Invoke(game_loop, delay)

def update():
    global pending_dir
    # steering
    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        d = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        d = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        d = (1, 0)
    if d and (d[0] != -direction[0] or d[1] != -direction[1]):
        pending_dir = d
    # restart
    if game_over and held_keys['r']:
        reset()
    # spin the food for flair
    if food:
        food.rotation_y += time.dt * 120
        food.rotation_x += time.dt * 60

reset()
Invoke(game_loop, 0.8)
app.run()
