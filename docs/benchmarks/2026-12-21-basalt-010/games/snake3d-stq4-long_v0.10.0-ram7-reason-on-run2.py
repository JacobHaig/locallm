from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# ---------- Scene ----------
camera.position = (0, 24, -20)
camera.look_at(Vec3(0, 0, 0))

Entity(model='plane', scale=GRID, origin_y=0.5,
       color=color.from_hex('#2e6b2e'),
       texture='white_cube', texture_scale=(GRID, GRID))

wall_color = color.from_hex('#1a3d1a')
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5,  GRID / 2 + 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -GRID / 2 - 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=( GRID / 2 + 0.25, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-GRID / 2 - 0.25, 0.5, 0), color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
status_text = Text(text='', origin=(0, 0), position=(0, 0.35), scale=1.5, color=color.red)

# ---------- Helpers ----------
def cell_pos(c):
    return Vec3(c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)

def free_cell():
    taken = set(snake_cells)
    while True:
        c = (random.randint(0, GRID - 1), random.randint(0, GRID - 1))
        if c not in taken:
            return c

# ---------- Game state ----------
snake_cells = []
snake_entities = []
direction = (1, 0)
pending_dir = (1, 0)
food_cell = None
food = None
score = 0
timer = 0.0
game_over = False

def add_segment(cell, is_head):
    e = Entity(model='cube', scale=0.9,
               position=cell_pos(cell),
               color=color.lime if is_head else color.green)
    snake_entities.append(e)

def build_snake():
    global snake_cells, snake_entities, direction, pending_dir
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    for i, c in enumerate(snake_cells):
        add_segment(c, i == 0)
    direction = (1, 0)
    pending_dir = (1, 0)

def spawn_food():
    global food_cell, food
    if food:
        destroy(food)
    food_cell = free_cell()
    food = Entity(model='cube', scale=0.8, position=cell_pos(food_cell),
                  color=color.red)

def step_delay():
    return max(0.06, 0.20 - score * 0.004)

def end_game():
    global game_over
    game_over = True
    status_text.text = 'GAME OVER - press R to restart'

def restart():
    global score, timer, game_over
    score = 0
    timer = 0.0
    game_over = False
    status_text.text = ''
    score_text.text = 'Score: 0'
    build_snake()
    spawn_food()

# ---------- Input ----------
def update():
    global timer

    if held_keys['r']:
        restart()
        return

    if not game_over:
        if held_keys['up arrow'] or held_keys['w']:
            if direction != (0, -1):
                pending_dir = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            if direction != (0, 1):
                pending_dir = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            if direction != (1, 0):
                pending_dir = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            if direction != (-1, 0):
                pending_dir = (1, 0)

    timer += time.dt
    if not game_over and timer >= step_delay():
        timer = 0.0
        step()

def step():
    global direction, pending_dir, snake_cells, score, game_over

    direction = pending_dir
    hx, hy = snake_cells[0]
    nx, ny = hx + direction[0], hy + direction[1]
    new_head = (nx, ny)

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return

    # self collision (tail cell will move away unless we eat,
    # but keep it simple: collide with current body)
    if new_head in snake_cells:
        end_game()
        return

    ate = (new_head == food_cell)

    # move entities to match new cell list
    add_segment(new_head, True)
    # recolor old head
    if len(snake_entities) > 1:
        snake_entities[-2].color = color.green

    snake_cells.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = 'Score: %d' % score
        spawn_food()
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())

# ---------- Start ----------
build_snake()
spawn_food()

app.run()
