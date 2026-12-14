from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.color = color.rgb(15, 15, 25)
scene.background_color = color.rgb(15, 15, 25)

def cell_to_world(c):
    x, z = c
    return Vec3(x - (GRID - 1) / 2, 0, z - (GRID - 1) / 2)

# --- floor ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), y=-0.05, color=color.rgb(40, 45, 55))
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', position=(p, 0, 0), scale=(0.03, 0.01, GRID), color=color.rgb(70, 75, 95))
    Entity(model='cube', position=(0, 0, p), scale=(GRID, 0.01, 0.03), color=color.rgb(70, 75, 95))

# --- walls ---
wall_col = color.rgb(70, 110, 200)
w = GRID / 2 + 0.25
Entity(model='cube', position=(0, 0.5, w), scale=(GRID + 1, 1, 0.5), color=wall_col)
Entity(model='cube', position=(0, 0.5, -w), scale=(GRID + 1, 1, 0.5), color=wall_col)
Entity(model='cube', position=(w, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_col)
Entity(model='cube', position=(-w, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_col)

# --- camera & light ---
cam = Camera(position=(0, 19, -17))
cam.look_at(Vec3(0, 0, 1))
light = DirectionalLight(y=60, rotation=(50, -30, 0), shadows=True)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.88, 0.45), scale=1.6, color=color.white)
gameover_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0), scale=2.2,
                     color=color.red, enabled=False)

# --- game state ---
snake_parts = []
cells = []
direction = (1, 0)
pending = (1, 0)
food = None
food_entity = None
alive = True
score = 0
move_interval = 0.22
timer = 0

def spawn_food():
    global food, food_entity
    occupied = set(cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.rgb(255, 200, 40))
    food_entity.position = Vec3(cell_to_world(food)) + Vec3(0, 0.45, 0)

def add_segment():
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.rgb(80, 220, 90))
    snake_parts.append(e)

def reset():
    global cells, direction, pending, alive, score, move_interval, timer
    for e in snake_parts:
        destroy(e)
    snake_parts.clear()
    cells = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending = (1, 0)
    alive = True
    score = 0
    move_interval = 0.22
    timer = 0
    for c in cells:
        add_segment()
    for i, c in enumerate(cells):
        snake_parts[i].position = Vec3(cell_to_world(c)) + Vec3(0, 0.45, 0)
    spawn_food()
    score_text.text = 'Score: 0'
    gameover_text.enabled = False

def input(key):
    if key == 'r':
        reset()

def update():
    global direction, pending, alive, score, move_interval, timer
    if food_entity is not None:
        food_entity.rotation.y += 90 * time.dt

    if not alive:
        return

    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            pending = (1, 0)
    elif held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            pending = (-1, 0)
    elif held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            pending = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            pending = (0, -1)

    timer += time.dt
    if timer < move_interval:
        return
    timer = 0

    direction = pending
    head = cells[0]
    new = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID) or new in cells:
        alive = False
        gameover_text.enabled = True
        return

    grow = (new == food)
    cells.insert(0, new)

    if grow:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.07, move_interval * 0.96)
        add_segment()
        spawn_food()
    else:
        cells.pop()

    for i, e in enumerate(snake_parts):
        e.position = Vec3(cell_to_world(cells[i])) + Vec3(0, 0.45, 0)
        e.y = 0.5 if i == 0 else 0.45
        e.color = color.rgb(140, 255, 160) if i == 0 else color.rgb(80, 220, 90)

reset()
app.run()
