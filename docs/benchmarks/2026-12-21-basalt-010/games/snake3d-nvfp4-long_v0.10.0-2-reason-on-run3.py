from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False
window.fps_counter.enabled = False

DirectionalLight(y=-1)

camera.position = (0, 24, -20)
camera.rotation_x = 52

# Board
floor = Entity(model='cube', position=(0, -0.25, 0), scale=(GRID, 0.5, GRID),
               color=color.rgb(35, 80, 40))

# subtle grid lines
for i in range(-GRID // 2, GRID // 2 + 1):
    Entity(model='cube', position=(i, 0.01, 0), scale=(0.03, 0.02, GRID), color=color.rgb(25, 60, 30))
    Entity(model='cube', position=(0, 0.01, i), scale=(GRID, 0.02, 0.03), color=color.rgb(25, 60, 30))

# Walls
def make_wall(x, z, sx, sz):
    Entity(model='cube', position=(x, 0.5, z), scale=(sx, 1, sz), color=color.rgb(140, 90, 50))

make_wall(0, GRID / 2 + 0.5, GRID + 2, 1)
make_wall(0, -GRID / 2 - 0.5, GRID + 2, 1)
make_wall(GRID / 2 + 0.5, 0, 1, GRID + 2)
make_wall(-GRID / 2 - 0.5, 0, 1, GRID + 2)

# UI
score_text = Text(text='', font='Vera', position=(-0.68, 0.42, 5), scale=2,
                  color=color.white, parent=camera)
game_over_text = Text(text='GAME OVER\npress R to restart', font='Vera', origin=(0, 0),
                      position=(0, 0.3, 5), scale=3, color=color.red, parent=camera, enabled=False)

# Game state
segments = []        # list of Entity, head first
snake_cells = []     # list of (x, y) grid coords, head first
direction = (0, 1)
pending_dir = (0, 1)
score = 0
game_over = False
move_timer = 0
food_cell = None
food = None

def cell_to_world(c):
    return ((c[0] - GRID / 2 + 0.5), 0.45, (c[1] - GRID / 2 + 0.5))

def make_segment_entity(cell, is_head):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=cell_to_world(cell),
               color=color.lime if is_head else color.rgb(0, 180, 60))
    return e

def spawn_food():
    global food, food_cell
    if food:
        destroy(food)
        food = None
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake_cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=cell_to_world(food_cell),
                  color=color.gold)

def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True

def reset_game():
    global segments, snake_cells, direction, pending_dir, score, game_over, move_timer, food_cell
    for e in segments:
        destroy(e)
    if food:
        destroy(food)
    segments = []
    snake_cells = []
    direction = (0, 1)
    pending_dir = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    food_cell = None
    game_over_text.enabled = False
    start = (GRID // 2, GRID // 2)
    for i in range(3):
        cell = (start[0], start[1] - i)
        snake_cells.append(cell)
        segments.append(make_segment_entity(cell, is_head=(i == 0)))
    spawn_food()

def step():
    global direction, pending_dir, score, snake_cells, segments
    # avoid reversing into yourself
    if len(snake_cells) > 1 and (pending_dir[0] == -direction[0] and pending_dir[1] == -direction[1]):
        pass
    else:
        direction = pending_dir

    head = snake_cells[0]
    new = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID:
        end_game()
        return

    eating = (new == food_cell)

    # self collision (tail cell frees up if not eating)
    body = snake_cells if eating else snake_cells[:-1]
    if new in body:
        end_game()
        return

    if not eating:
        tail = snake_cells.pop()
        segments.pop().destroy()

    snake_cells.insert(0, new)
    segments.insert(0, make_segment_entity(new, is_head=True))

    if eating:
        score += 1
        spawn_food()

def try_dir(d):
    global pending_dir
    if game_over:
        return
    # block direct reversal relative to current move
    if len(snake_cells) > 1 and d[0] == -direction[0] and d[1] == -direction[1]:
        return
    pending_dir = d

def input(key):
    if key == 'r':
        reset_game()
        return
    if key in ('up arrow', 'w'):
        try_dir((0, 1))
    elif key in ('down arrow', 's'):
        try_dir((0, -1))
    elif key in ('left arrow', 'a'):
        try_dir((-1, 0))
    elif key in ('right arrow', 'd'):
        try_dir((1, 0))

def update(dt):
    global move_timer
    if food:
        food.rotation_y += 120 * dt
        food.rotation_x += 60 * dt
    score_text.text = 'Score: {}'.format(score)
    if game_over:
        return
    delay = max(0.07, 0.25 - score * 0.01)
    move_timer += dt
    if move_timer >= delay:
        move_timer = 0
        step()

reset_game()
app.run()
