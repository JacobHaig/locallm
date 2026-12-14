from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2.0

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# ---------- Board ----------
board = Entity(
    model='plane',
    scale=(GRID, 1, GRID),
    texture='white_cube',
    texture_scale=(GRID, GRID),
    color=color.from_hex('#3a7d34'),
    double_sided=True,
)

wall_col = color.from_hex('#1b4d1f')
t = 1.0
Entity(model='cube', scale=(GRID + 2 * t, 1, t), position=(0, 0.5, -(HALF + 1)), color=wall_col)
Entity(model='cube', scale=(GRID + 2 * t, 1, t), position=(0, 0.5, HALF + 1), color=wall_col)
Entity(model='cube', scale=(t, 1, GRID + 2 * t), position=(-(HALF + 1), 0.5, 0), color=wall_col)
Entity(model='cube', scale=(t, 1, GRID + 2 * t), position=(HALF + 1, 0.5, 0), color=wall_col)

# ---------- Camera ----------
camera.position = (0, 26, -22)
camera.rotation = (50, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, parent=camera.ui, color=color.white)
gameover_text = Text(
    text='GAME OVER\nPress R to restart',
    origin=(0, 0), scale=2.2, parent=camera.ui,
    color=color.red, enabled=False
)

# ---------- Game state ----------
def cell_pos(gx, gz):
    return Vec3(gx - HALF, 0.5, gz - HALF)

snake_cells = []
snake_entities = []
direction = (1, 0)
dir_queue = []
food_cell = None
food = None
score = 0
game_over = False
step_timer = 0.0
interval = 0.22

def spawn_food():
    global food_cell, food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.red, position=cell_pos(*food_cell))
    food.position = cell_pos(*food_cell)

def reset():
    global snake_cells, snake_entities, direction, dir_queue
    global score, game_over, step_timer, interval, food
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_cells = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    for i, (gx, gz) in enumerate(snake_cells):
        e = Entity(model='cube', scale=0.9, position=cell_pos(gx, gz),
                   color=color.lime if i == 0 else color.green)
        snake_entities.append(e)
    direction = (1, 0)
    dir_queue = []
    score = 0
    game_over = False
    step_timer = 0.0
    interval = 0.22
    gameover_text.enabled = False
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.red)
    spawn_food()

reset()

key_map = {
    'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0),
    'up arrow': (0, 1), 'down arrow': (0, -1),
    'left arrow': (-1, 0), 'right arrow': (1, 0),
}

def input(key):
    global direction
    if key == 'r' and game_over:
        reset()
        return
    if game_over:
        return
    if key in key_map:
        nd = key_map[key]
        last = dir_queue[-1] if dir_queue else direction
        if nd != last and not (nd[0] == -last[0] and nd[1] == -last[1]):
            dir_queue.append(nd)

def end_game():
    global game_over
    game_over = True
    gameover_text.enabled = True

def step():
    global score, interval
    if dir_queue:
        direction = dir_queue.pop(0)

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    hit_wall = not (0 <= nx < GRID and 0 <= nz < GRID)
    eating = (nx == food_cell and not hit_wall)
    body = snake_cells if eating else snake_cells[:-1]
    hit_self = not hit_wall and (nx, nz) in body

    if hit_wall or hit_self:
        end_game()
        return

    snake_cells.insert(0, (nx, nz))

    if eating:
        new_entity = Entity(model='cube', scale=0.9, position=cell_pos(*snake_cells[-1]), color=color.green)
        snake_entities.append(new_entity)
        score += 1
        interval = max(0.07, 0.22 - score * 0.006)
        spawn_food()
    else:
        snake_cells.pop()

    for i, (gx, gz) in enumerate(snake_cells):
        e = snake_entities[i]
        e.position = cell_pos(gx, gz)
        e.color = color.lime if i == 0 else color.green

def update():
    global step_timer
    if food is not None:
        food.y = 0.5 + abs(sin(time.time() * 4)) * 0.25
        food.rotation_y += time.dt * 90
    score_text.text = f'Score: {score}'
    if game_over:
        return
    step_timer += time.dt
    if step_timer >= interval:
        step_timer = 0
        step()

app.run()
