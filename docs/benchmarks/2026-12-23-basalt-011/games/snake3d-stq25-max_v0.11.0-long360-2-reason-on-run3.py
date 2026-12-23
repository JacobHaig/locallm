from ursina import *
import random

# ----------------------------------------------------------------------
# 3D Snake - single file, Ursina engine
# ----------------------------------------------------------------------

GRID = 20          # board is 20x20 cells
BASE_SPEED = 0.22  # seconds per step at score 0
MIN_SPEED = 0.07   # fastest allowed step time
STEP_PER_POINT = 0.006  # how much faster per point eaten

def cell_to_world(cx, cy):
    """Convert grid cell (0..19, 0..19) to world position (y is up)."""
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cy - GRID / 2 + 0.5)

# ----------------------------------------------------------------------
# App / scene setup
# ----------------------------------------------------------------------
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

DirectionalLight()
PointLight(color=color.yellow, shadows=True)
camera.position = (0, 26, -20)
camera.rotation = (52, 0, 0)

# ground
ground = Entity(model='plane', scale=(GRID, 1, GRID),
                position=(0, -0.05, 0), color=color.rgb(30, 110, 55))

# grid lines
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.02, 0),
           color=color.rgb(20, 80, 40))
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.02, p),
           color=color.rgb(20, 80, 40))

# walls
wall_color = color.rgb(110, 110, 130)
Entity(model='cube', scale=(GRID + 2, 1.6, 1), position=(0, 0.3, -GRID / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1.6, 1), position=(0, 0.3,  GRID / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1.6, GRID),     position=(-GRID / 2 - 0.5, 0.3, 0), color=wall_color)
Entity(model='cube', scale=(1, 1.6, GRID),     position=( GRID / 2 + 0.5, 0.3, 0), color=wall_color)

# ----------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------
score_text = Text('', position=(-0.86, 0.44), scale=1.4, color=color.white)
game_over_text = Text('', origin=(0, 0), scale=2.2, color=color.orange, anchor_v='center')

# ----------------------------------------------------------------------
# Game state
# ----------------------------------------------------------------------
snake = []            # list of (cx, cy) cells, index 0 = head
snake_entities = []   # parallel list of cube entities
direction = (1, 0)    # current movement direction (x, y) on the grid
dir_queue = []        # buffered steering inputs
food = None
food_pos = (0, 0)
score = 0
alive = True
move_timer = 0.0

HEAD_COLOR = color.rgb(20, 200, 90)
BODY_COLOR = color.rgb(60, 230, 120)

def make_segment(cell):
    return Entity(model='cube', scale=0.9, position=cell_to_world(*cell), color=BODY_COLOR)

def spawn_food():
    global food_pos, food
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if not free:  # snake fills the board - you win!
        alive = False
        game_over_text.text = 'YOU WIN!\nPress R to play again'
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.rgb(255, 60, 60))
    food.position = cell_to_world(*food_pos)

def start_game():
    global snake, snake_entities, direction, dir_queue, score, alive, move_timer, food
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    for cell in snake:
        snake_entities.append(make_segment(cell))
    snake_entities[0].color = HEAD_COLOR
    direction = (1, 0)
    dir_queue = []
    score = 0
    alive = True
    move_timer = 0.0
    game_over_text.text = ''
    spawn_food()
    score_text.text = f'Score: {score}'

def die():
    global alive
    alive = False
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'

def step():
    global direction, score
    # apply buffered steering input
    if dir_queue:
        direction = dir_queue.pop(0)

    head = snake[0]
    nx = head[0] + direction[0]
    ny = head[1] + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        die()
        return

    eating = ((nx, ny) == food_pos)

    # self collision (tail cell is vacated unless we grow, so ignore it then)
    cells_to_check = snake if eating else snake[:-1]
    if (nx, ny) in cells_to_check:
        die()
        return

    # remove tail if not growing
    if not eating:
        snake.pop()
        destroy(snake_entities.pop())

    # previous head turns into body
    if snake_entities:
        snake_entities[0].color = BODY_COLOR

    # new head segment
    snake.insert(0, (nx, ny))
    head_ent = make_segment((nx, ny))
    head_ent.color = HEAD_COLOR
    snake_entities.insert(0, head_ent)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()

def try_turn(new_dir):
    last = dir_queue[-1] if dir_queue else direction
    if new_dir != last and new_dir != (-last[0], -last[1]):
        dir_queue.append(new_dir)

def input(key):
    if key in ('up arrow', 'w'):
        try_turn((0, 1))
    elif key in ('down arrow', 's'):
        try_turn((0, -1))
    elif key in ('left arrow', 'a'):
        try_turn((-1, 0))
    elif key in ('right arrow', 'd'):
        try_turn((1, 0))
    elif key == 'r':
        start_game()

def update():
    global move_timer
    if alive:
        move_timer += time.dt
        interval = max(MIN_SPEED, BASE_SPEED - score * STEP_PER_POINT)
        if move_timer >= interval:
            move_timer = 0.0
            step()
    if food is not None:
        food.rotation_y += 120 * time.dt
        food.rotation_x += 60 * time.dt

start_game()
app.run()
