from ursina import *
import random
import math

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
application.background_color = color.from_hex('#101418')

center = Vec3(GRID / 2 - 0.5, 0, GRID / 2 - 0.5)

# board floor + checker tiles
floor = Entity(model='cube', scale=(GRID + 2, 0.5, GRID + 2),
               position=(center.x, -0.25, center.z),
               color=color.from_hex('#1e2b1e'))
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='plane', scale=1, position=(x, 0.01, z),
                   color=color.from_hex('#263a26'))

# walls
wall_color = color.from_hex('#666655')
def add_wall(pos, scl):
    Entity(model='cube', position=pos, scale=scl, color=wall_color)
add_wall((-1, 0.5, center.z), (1, 1, GRID + 1))
add_wall((GRID, 0.5, center.z), (1, 1, GRID + 1))
add_wall((center.x, 0.5, -1), (GRID + 1, 1, 1))
add_wall((center.x, 0.5, GRID), (GRID + 1, 1, 1))

# camera looking down at an angle
camera.position = (center.x, 16, center.z - 16)
camera.rotation_x = 40

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  parent=camera, color=color.white)
hint_text = Text(text='WASD / Arrow keys to steer  -  R to restart',
                 position=(-0.85, -0.45), scale=1,
                 parent=camera, color=color.gray)
game_over_text = Text(text='GAME OVER - press R to restart',
                      position=(0, 0), scale=2, anchor='center',
                      parent=camera, color=color.red, enabled=False)

# game state
snake_cells = []
snake_entities = []
direction = Vec3(1, 0, 0)
pending_direction = Vec3(1, 0, 0)
food = None
food_cell = None
score = 0
game_over = False
move_timer = 0.0

def cell_pos(c):
    return Vec3(c[0], 0.5, c[1])

def move_interval():
    # speed increases gradually as score grows
    return max(0.06, 0.22 - score * 0.005)

def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.red)
    food.position = cell_pos(food_cell)

def reset():
    global snake_cells, snake_entities, direction, pending_direction
    global score, game_over, move_timer, food
    for e in snake_entities:
        destroy(e)
    if food is not None:
        destroy(food)
        food = None
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    direction = Vec3(1, 0, 0)
    pending_direction = direction
    score = 0
    game_over = False
    move_timer = 0.0
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    snake_entities = []
    for i, c in enumerate(snake_cells):
        col = color.from_hex('#8dff3f') if i == 0 else color.lime
        snake_entities.append(
            Entity(model='cube', scale=0.9, position=cell_pos(c), color=col))
    spawn_food()

def step():
    global direction, score, game_over
    direction = pending_direction
    hx, hz = snake_cells[0]
    nx, nz = hx + int(direction.x), hz + int(direction.z)
    # wall or self collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in snake_cells:
        game_over = True
        game_over_text.enabled = True
        return
    tail = snake_cells.pop()
    snake_cells.insert(0, (nx, nz))
    snake_entities[0].position = cell_pos((nx, nz))
    if (nx, nz) == food_cell:
        score += 1
        score_text.text = f'Score: {score}'
        snake_cells.append(tail)
        snake_entities.append(
            Entity(model='cube', scale=0.9, position=cell_pos(tail),
                   color=color.lime))
        spawn_food()
    else:
        snake_cells.append(tail)
        moved = snake_entities.pop()
        moved.position = cell_pos(tail)
        snake_entities.append(moved)

def update():
    global move_timer
    if food is not None:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + math.sin(time.real_time * 4) * 0.12
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval():
        move_timer = 0.0
        step()

DIRS = {
    'w': (0, -1), 'arrow up': (0, -1),
    's': (0, 1), 'arrow down': (0, 1),
    'a': (-1, 0), 'arrow left': (-1, 0),
    'd': (1, 0), 'arrow right': (1, 0),
}

def on_key_press(key, modifiers):
    global pending_direction
    if key in DIRS:
        dx, dz = DIRS[key]
        nd = Vec3(dx, 0, dz)
        if nd != -direction:  # can't reverse into yourself
            pending_direction = nd
    if key == 'r':
        reset()

reset()
app.run()
