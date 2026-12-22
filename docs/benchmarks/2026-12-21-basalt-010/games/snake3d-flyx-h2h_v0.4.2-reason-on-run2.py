from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

# ---------- Scene ----------
board = Entity(model='plane', scale=(GRID, 1, GRID), y=0,
               color=color.from_hex('#22334a'))

wall_h, wall_t = 0.6, 0.5
def make_wall(pos, scl):
    Entity(model='cube', position=pos, scale=scl, color=color.gray(0.5))

half = GRID / 2 + wall_t / 2
make_wall((0, wall_h / 2,  half), (GRID + 2 * wall_t, wall_h, wall_t))
make_wall((0, wall_h / 2, -half), (GRID + 2 * wall_t, wall_h, wall_t))
make_wall(( half, wall_h / 2, 0), (wall_t, wall_h, GRID))
make_wall((-half, wall_h / 2, 0), (wall_t, wall_h, GRID))

# Checker pattern for readability
for gx in range(GRID):
    for gz in range(GRID):
        if (gx + gz) % 2 == 0:
            wx, wz = gx - GRID / 2 + 0.5, gz - GRID / 2 + 0.5
            Entity(model='cube', position=(wx, 0.01, wz),
                   scale=(0.96, 0.02, 0.96), color=color.from_hex('#2b4060'))

camera.position = (0, 17, 14)
camera.rotation = (52, 0, 0)

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, parent=camera.ui)
game_over_text = Text(text='', position=(0, 0), scale=2.2, origin=(0, 0),
                      color=color.red, parent=camera.ui, enabled=False)

# ---------- Game state ----------
def grid_to_world(gx, gz):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)

snake = []            # list of (gx, gz), head first
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0

def base_delay():
    return max(0.07, 0.20 - score * 0.006)

def spawn_food():
    global food
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        trigger_game_over()
        return
    gx, gz = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, color=color.orange,
                  position=grid_to_world(gx, gz))

def add_segment(gx, gz, head=False):
    e = Entity(model='cube', scale=0.9,
               color=color.lime if head else color.green,
               position=grid_to_world(gx, gz))
    snake_entities.append(e)

def reset_game():
    global snake, snake_entities, direction, pending_direction
    global food, score, game_over, move_timer
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
        food = None
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    snake_entities = []
    for i, (gx, gz) in enumerate(snake):
        add_segment(gx, gz, head=(i == 0))
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    game_over_text.enabled = False
    spawn_food()
    score_text.text = f'Score: {score}'

def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True

def step():
    global direction, pending_direction, score, food

    direction = pending_direction
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        trigger_game_over()
        return

    eating = (food is not None and abs(food.position.x - grid_to_world(nx, nz).x) < 0.01
              and abs(food.position.z - grid_to_world(nx, nz).z) < 0.01)

    # self collision (tail cell is fine if not eating)
    body = snake[:-1] if not eating else snake
    if (nx, nz) in body:
        trigger_game_over()
        return

    # add new head
    snake.insert(0, (nx, nz))
    add_segment(nx, nz, head=True)
    # recolor head, previous head becomes body
    snake_entities[0].color = color.lime
    if len(snake_entities) > 1:
        snake_entities[1].color = color.green

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
        e = snake_entities.pop()
        destroy(e)

# ---------- Input ----------
def input(key):
    global pending_direction, game_over
    dirs = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs:
        new = dirs[key]
        # prevent direct reversal
        if new[0] != -direction[0] or new[1] != -direction[1]:
            pending_direction = new
    if key == 'r' and game_over:
        reset_game()

# ---------- Main loop ----------
def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= base_delay():
        move_timer = 0.0
        step()

reset_game()
app.run()
