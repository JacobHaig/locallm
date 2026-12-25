from ursina import *
import random

GRID = 20
CENTER = (GRID - 1) / 2

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(12, 12, 22)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- lighting & camera ----------
AmbientLight(color=color.rgb(70, 75, 95))
DirectionalLight(rotation=(50, -35, 0), color=color.rgb(255, 255, 235))

Camera(position=(0, 19, -16), rotation=(48, 0, 0), sky_dome=Sky())

# ---------- board ----------
def world_pos(cell):
    return Vec3(cell[0] - CENTER, 0.5, cell[1] - CENTER)

for x in range(GRID):
    for z in range(GRID):
        tile_color = color.rgb(48, 58, 74) if (x + z) % 2 == 0 else color.rgb(34, 44, 58)
        Entity(model='cube', scale=(1, 0.1, 1),
               position=Vec3(x - CENTER, -0.05, z - CENTER),
               color=tile_color)

edge = color.rgb(130, 150, 180)
Entity(model='cube', scale=(GRID + 1.0, 0.6, 0.5), position=(0, 0.2, -10.75), color=edge)
Entity(model='cube', scale=(GRID + 1.0, 0.6, 0.5), position=(0, 0.2,  10.75), color=edge)
Entity(model='cube', scale=(0.5, 0.6, GRID + 1.0), position=(-10.75, 0.2, 0), color=edge)
Entity(model='cube', scale=(0.5, 0.6, GRID + 1.0), position=( 10.75, 0.2, 0), color=edge)

score_text = Text(text='Score: 0', position=(-0.85, 0.44), scale=1.6, color=color.white)

# ---------- game state ----------
segments = []
cells = []
direction = (0, 1)
pending = None
food = None
food_cell = None
alive = True
score = 0
interval = 0.25
acc = 0.0
game_over_text = None


def make_segment(cell, is_head=False):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9), position=world_pos(cell),
                  color=color.rgb(110, 230, 120) if is_head else color.rgb(50, 160, 85))


def spawn_food():
    global food, food_cell, alive, game_over_text
    if food:
        destroy(food)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells]
    if not free:
        alive = False
        game_over_text = Text(text='YOU WIN!\nPress R to play again',
                              position=(0, 0.05), scale=2.5, color=color.yellow)
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=world_pos(food_cell), color=color.red)


def game_over():
    global alive, game_over_text
    alive = False
    for i, seg in enumerate(segments):
        seg.color = color.rgb(255, 90, 90) if i == 0 else color.rgb(190, 60, 60)
    game_over_text = Text(text='GAME OVER\nPress R to restart',
                          position=(0, 0.05), scale=2.5, color=color.red)


def reset():
    global segments, cells, direction, pending, alive, score, interval, acc
    global food, food_cell, game_over_text
    for seg in segments:
        destroy(seg)
    if food:
        destroy(food)
    if game_over_text:
        destroy(game_over_text)

    segments, cells = [], []
    for i, c in enumerate([(10, 10), (10, 9), (10, 8)]):
        cells.append(c)
        segments.append(make_segment(c, i == 0))

    direction = (0, 1)
    pending = None
    alive = True
    score = 0
    interval = 0.25
    acc = 0.0
    game_over_text = None
    food = None
    food_cell = None
    score_text.text = 'Score: 0'
    spawn_food()


def step():
    global direction, pending, alive, score, interval, food_cell
    if pending is not None:
        if pending != (-direction[0], -direction[1]):
            direction = pending
        pending = None

    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over()
        return

    eating = (nx, nz) == food_cell
    body_to_check = cells if eating else cells[:-1]
    if (nx, nz) in body_to_check:
        game_over()
        return

    cells.insert(0, (nx, nz))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        interval = max(0.08, 0.25 - score * 0.007)
        segments[0].color = color.rgb(50, 160, 85)
        segments.insert(0, make_segment((nx, nz), is_head=True))
        spawn_food()
    else:
        cells.pop()
        destroy(segments.pop())

    for seg, cell in zip(segments, cells):
        seg.position = world_pos(cell)


def update():
    global acc
    if food:
        food.rotation.y += time.dt * 120
        food.rotation.z += time.dt * 60
        food.y = 0.5 + sin(time.time() * 4) * 0.15
    if not alive:
        return
    acc += time.dt
    if acc >= interval:
        acc = 0.0
        step()


def input(key):
    global pending, alive
    dirs = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs and alive:
        pending = dirs[key]
    if key == 'r':
        reset()
    if key == 'escape':
        quit()


reset()
app.run()
