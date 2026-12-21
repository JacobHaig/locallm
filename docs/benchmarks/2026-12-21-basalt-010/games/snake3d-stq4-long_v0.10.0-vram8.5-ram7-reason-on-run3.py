from ursina import *
import random
import math

GRID = 20
OFF = (GRID - 1) / 2.0
BASE_INTERVAL = 0.22
MIN_INTERVAL = 0.08

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 19, -16)
camera.rotation_x = 50

# ---- board ----
floor = Entity(model='plane', scale=(GRID, 1, GRID), y=-0.5, color=color.from_hex('#2e7d32'))
wall_h = 0.6
wall_color = color.from_hex('#8d6e63')
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), y=wall_h / 2 - 0.5, z=-OFF - 0.75, color=wall_color)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), y=wall_h / 2 - 0.5, z=OFF + 0.75, color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 2), y=wall_h / 2 - 0.5, x=-OFF - 0.75, color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 2), y=wall_h / 2 - 0.5, x=OFF + 0.75, color=wall_color)

# grid lines
for i in range(GRID + 1):
    p = i - OFF - 0.5
    Entity(model='cube', scale=(GRID, 0.01, 0.03), y=-0.49, z=p, color=color.rgba(0, 0, 0, 60))
    Entity(model='cube', scale=(0.03, 0.01, GRID), y=-0.49, x=p, color=color.rgba(0, 0, 0, 60))

# ---- ui ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, origin=(-0.5, 0.5), color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, origin=(-0.5, 0.5), color=color.light_gray)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3,
                      origin=(0, 0), color=color.red)
game_over_text.enabled = False

# ---- game state ----
snake_cells = []
snake_entities = []
direction = (1, 0)
pending_dir = (1, 0)
food_cell = None
food_entity = None
alive = True
move_interval = BASE_INTERVAL
move_timer = 0.0
score = 0


def world(cell):
    return Vec3(cell[0] - OFF, 0.0, cell[1] - OFF)


def free_cells():
    occupied = set(snake_cells)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]


def spawn_food():
    global food_entity, food_cell
    cells = free_cells()
    if not cells:
        return
    food_cell = random.choice(cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.7, color=color.red, position=world(food_cell), y=0.0)


def add_segment():
    ent = Entity(model='cube', scale=0.85, color=color.from_hex('#43a047'))
    snake_entities.append(ent)


def reset():
    global snake_cells, snake_entities, direction, pending_dir, alive, move_interval
    global move_timer, score, food_cell, food_entity
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    snake_cells = [(GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2), (GRID // 2 - 3, GRID // 2)]
    snake_entities = []
    direction = (1, 0)
    pending_dir = (1, 0)
    alive = True
    move_interval = BASE_INTERVAL
    move_timer = 0.0
    score = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    for c in snake_cells:
        add_segment()
    refresh_snake_positions()
    spawn_food()


def refresh_snake_positions():
    for i, cell in enumerate(snake_cells):
        e = snake_entities[i]
        e.position = world(cell)
        e.y = 0.1 if i == 0 else 0.0
    snake_entities[0].color = color.from_hex('#1b5e20')


def game_over():
    global alive
    alive = False
    game_over_text.enabled = True


def step():
    global direction, pending_dir, score, move_interval, food_cell
    direction = pending_dir
    head = (snake_cells[0][0] + direction[0], snake_cells[0][1] + direction[1])
    # wall collision
    if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID:
        game_over()
        return
    # self collision (tail cell will move away unless we just grew)
    eating = (head == food_cell)
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if head in body_to_check:
        game_over()
        return
    snake_cells.insert(0, head)
    if eating:
        score += 1
        score_text.text = 'Score: %d' % score
        move_interval = max(MIN_INTERVAL, move_interval - 0.006)
        speed_text.text = 'Speed: %.2f' % (1.0 / move_interval)
        add_segment()
        spawn_food()
    else:
        snake_cells.pop()
    refresh_snake_positions()


def update():
    global move_timer
    if not alive:
        return
    if food_entity:
        food_entity.scale = 0.65 + 0.1 * math.sin(time.real_time * 6.0)
        food_entity.rotation_y += time.dt * 90
    move_timer += time.dt
    while move_timer >= move_interval and alive:
        move_timer -= move_interval
        step()


def input(key):
    global pending_dir, alive
    if key == 'r':
        reset()
        return
    if not alive:
        return
    d = None
    if key in ('right arrow', 'd'):
        d = (1, 0)
    elif key in ('left arrow', 'a'):
        d = (-1, 0)
    elif key in ('up arrow', 'w'):
        d = (0, 1)
    elif key in ('down arrow', 's'):
        d = (0, -1)
    if d:
        if len(snake_cells) > 1 and d[0] == -direction[0] and d[1] == -direction[1]:
            return
        pending_dir = d


reset()
app.run()
