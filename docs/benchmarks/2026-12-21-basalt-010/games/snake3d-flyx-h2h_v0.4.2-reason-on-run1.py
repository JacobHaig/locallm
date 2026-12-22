from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
scene.background.color = color.rgb(15, 15, 25)

DirectionalLight(y=30, rotation=(55, -35, 0), shadows=True)
AmbientLight(color=color.rgba(0.35, 0.35, 0.45, 1))

camera.position = (0, 24, -22)
camera.rotation_x = 52

# Board
Entity(model='cube', scale=(GRID, 0.5, GRID), y=-0.25, color=color.rgb(45, 90, 55), collider=None)
# Checker tiles for readability
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(0.96, 0.02, 0.96),
                   position=(x - GRID / 2 + 0.5, 0.01, z - GRID / 2 + 0.5),
                   color=color.rgb(55, 105, 65), collider=None)

# Walls
wall_color = color.rgb(100, 75, 50)
walls = [
    ((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1.0, 1)),
    ((0, 0.5, GRID / 2 + 0.5), (GRID + 2, 1.0, 1)),
    ((-GRID / 2 - 0.5, 0.5, 0), (1, 1.0, GRID)),
    ((GRID / 2 + 0.5, 0.5, 0), (1, 1.0, GRID)),
]
for pos, sc in walls:
    Entity(model='cube', position=pos, scale=sc, color=wall_color, collider=None)

score_text = Text(text='Score: 0', position=(0, 3.5, 0), billboard=True,
                  origin_y='center', scale=1.4, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 5.5, 0),
                      billboard=True, origin_y='center', scale=1.8,
                      color=color.rgb(255, 60, 60))
game_over_text.enabled = False

def cell_to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

# Game state
snake_cells = []
segments = []
food = None
food_pos = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
interval = 0.25
move_timer = 0.0
game_over = False

def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    if not free:
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.rgb(230, 60, 60),
                      texture='sphere', collider=None)
    food.position = cell_to_world(*food_pos)

def reset():
    global snake_cells, segments, direction, next_direction, score
    global interval, move_timer, game_over, food_pos
    for ent in segments:
        destroy(ent)
    segments = []
    start_x, start_z = GRID // 2, GRID // 2
    snake_cells = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    interval = 0.25
    move_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    for (x, z) in snake_cells:
        is_head = (snake_cells.index((x, z)) == 0)
        e = Entity(model='cube', scale=0.9, position=cell_to_world(x, z),
                   color=color.rgb(80, 220, 90) if is_head else color.rgb(40, 170, 70),
                   collider=None)
        segments.append(e)
    spawn_food()

def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True

def step():
    global snake_cells, direction, score, interval, food_pos
    direction = next_direction
    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # Wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return
    # Self collision
    if (nx, nz) in snake_cells:
        end_game()
        return

    snake_cells.insert(0, (nx, nz))

    if (nx, nz) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(0.08, interval - 0.006)
        # grow: add a new head segment
        segments.insert(0, Entity(model='cube', scale=0.9, collider=None,
                                  color=color.rgb(80, 220, 90)))
        spawn_food()
    else:
        snake_cells.pop()
        destroy(segments.pop())

    # Recolor: head bright, body green
    for i, e in enumerate(segments):
        e.color = color.rgb(80, 220, 90) if i == 0 else color.rgb(40, 170, 70)
        e.position = cell_to_world(*snake_cells[i])

def input(key):
    global direction, next_direction
    if key == 'r' and game_over:
        reset()
        return
    if game_over:
        return
    candidates = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in candidates:
        nd = candidates[key]
        if len(snake_cells) > 1 and nd == (-direction[0], -direction[1]):
            return
        next_direction = nd

def update():
    global move_timer
    if food is not None:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + math.sin(time.time() * 5) * 0.12
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= interval:
        move_timer = 0.0
        step()

reset()
app.run()
