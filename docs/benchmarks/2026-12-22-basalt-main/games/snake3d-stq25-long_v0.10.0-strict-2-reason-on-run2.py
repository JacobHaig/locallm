from ursina import *
import random

GRID = 20
START_INTERVAL = 0.22   # seconds per step
MIN_INTERVAL = 0.07
SPEEDUP_PER_FOOD = 0.004

def cell_to_world(cell):
    x, z = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

app = Ursina()
window.title = '3D Snake'

# --- camera looking down at the board ---
camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)

DirectionalLight(rotation=(45, -30, 0))

# --- board ---
board = Entity(model='plane', scale=(GRID + 2, GRID + 2), position=(0, -0.01, 0),
               color=color.hex('#2f7d32'), texture='grid',
               texture_scale=(GRID + 2, GRID + 2))

# --- walls ---
def make_wall(pos, scale):
    return Entity(model='cube', position=pos, scale=scale, color=color.azure)

make_wall((0, 0.5, -(GRID / 2 + 0.5)), (GRID + 2, 1, 1))
make_wall((0, 0.5, (GRID / 2 + 0.5)), (GRID + 2, 1, 1))
make_wall((-(GRID / 2 + 0.5), 0.5, 0), (1, 1, GRID + 2))
make_wall((GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID + 2))

# --- food ---
food_entity = Entity(model='cube', scale=0.8, color=color.red)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, parent=camera.ui)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      scale=1.8, color=color.red, parent=camera.ui, visible=False)

# --- game state ---
snake = []
snake_entities = []
direction = (0, 1)
next_direction = (0, 1)
food = (0, 0)
score = 0
game_over = False
move_timer = 0.0

def move_interval():
    return max(MIN_INTERVAL, START_INTERVAL - score * SPEEDUP_PER_FOOD)

def draw_snake():
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    n = len(snake)
    for i, cell in enumerate(snake):
        if n > 1:
            c = color.lerp(color.lime, color.green, i / (n - 1))
        else:
            c = color.lime
        snake_entities.append(
            Entity(model='cube', scale=0.9, position=cell_to_world(cell), color=c))

def spawn_food():
    global food, game_over
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.visible = True
        game_over = True
        return
    food = random.choice(free)
    food_entity.position = cell_to_world(food)

def end_game():
    global game_over
    game_over = True
    game_over_text.visible = True

def restart():
    global snake, direction, next_direction, score, game_over, move_timer
    snake = [(10, 10), (10, 9), (10, 8)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    game_over_text.text = 'GAME OVER\nPress R to restart'
    spawn_food()
    draw_snake()

def step():
    global snake, direction, next_direction, score, food
    direction = next_direction
    head = snake[0]
    nx, nz = head[0] + direction[0], head[1] + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    eating = (nx, nz) == food
    body_to_check = snake if eating else snake[:-1]
    if (nx, nz) in body_to_check:
        end_game()
        return

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
    draw_snake()

def update():
    global move_timer

    if game_over:
        if held_keys['r']:
            restart()
        return

    # steering
    if held_keys['up arrow'] or held_keys['w']:
        candidate = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        candidate = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        candidate = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        candidate = (1, 0)
    else:
        candidate = None

    if candidate is not None:
        opposite = (-direction[0], -direction[1])
        if candidate != direction and candidate != opposite:
            next_direction = candidate

    # step timer
    move_timer += time.dt
    if move_timer >= move_interval():
        move_timer = 0.0
        step()

    # food animation
    food_entity.rotation_y += 120 * time.dt
    food_entity.y = 0.5 + sin(time.time() * 4) * 0.15

restart()
app.run()
