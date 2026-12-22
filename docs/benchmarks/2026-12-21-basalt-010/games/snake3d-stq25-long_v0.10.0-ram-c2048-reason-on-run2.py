from ursina import *
import time as utime

# ---------------------------------------------------------------- settings
GRID = 20                 # 20 x 20 board
BASE_STEP = 0.18          # seconds per move at score 0
MIN_STEP = 0.055          # fastest allowed move interval
SPEEDUP_PER_FOOD = 0.006  # how much faster each apple makes you

# ---------------------------------------------------------------- app / window
app = Ursina()
window.title = '3D Snake'
window.size = (1280, 720)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 19, -17)
camera.rotation = (48, 0, 0)
camera.fov = 70

# ---------------------------------------------------------------- board
Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=rgb(40, 78, 52))

for i in range(GRID + 1):
    o = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(o, 0.02, 0),
           color=rgb(75, 115, 85))
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, o),
           color=rgb(75, 115, 85))

WT, WH = 0.7, GRID / 2 + 0.35
Entity(model='cube', scale=(GRID + 2 * WT, 1.0, WT), position=(0, 0.5, -WH), color=rgb(125, 100, 80))
Entity(model='cube', scale=(GRID + 2 * WT, 1.0, WT), position=(0, 0.5, WH), color=rgb(125, 100, 80))
Entity(model='cube', scale=(WT, 1.0, GRID), position=(-WH, 0.5, 0), color=rgb(125, 100, 80))
Entity(model='cube', scale=(WT, 1.0, GRID), position=(WH, 0.5, 0), color=rgb(125, 100, 80))

# ---------------------------------------------------------------- ui
score_text = Text(text='Score: 0', position=(-0.86, 0.45), scale=1.5,
                  color=color.white, parent=camera)
hint_text = Text(text='Arrows / WASD  move     |     R  restart     |     ESC  quit',
                 position=(0, -0.45), scale=1.0, anchor_x='center',
                 color=rgb(170, 170, 170), parent=camera)
status_text = Text(text='', position=(0, 0.08), scale=2.4, anchor_x='center',
                   anchor_y='center', color=color.orange, parent=camera)
status_sub = Text(text='', position=(0, -0.06), scale=1.2, anchor_x='center',
                  anchor_y='center', color=color.white, parent=camera)

# ---------------------------------------------------------------- state
snake_cells = []      # list of (gx, gz), index 0 = head
snake_entities = []   # parallel list of cube entities
direction = (0, 1)
pending = (0, 1)
food_cell = None
food = None
score = 0
alive = True
step_timer = 0.0
last_time = utime.time()

KEYMAP = {
    'up arrow':   (0, 1),  'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def world_pos(cell):
    gx, gz = cell
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


def free_cells():
    taken = set(snake_cells)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]


def step_time():
    return max(MIN_STEP, BASE_STEP - score * SPEEDUP_PER_FOOD)


def spawn_food():
    global food_cell, food
    cells = free_cells()
    if not cells:
        food_cell = None
        end_game('YOU WIN!')
        return
    food_cell = choice(cells)
    food = Entity(model='cube', scale=0.9, position=world_pos(food_cell),
                  color=color.red)


def end_game(message):
    global alive
    alive = False
    status_text.text = message
    status_sub.text = 'Press R to restart'


def reset():
    global snake_cells, snake_entities, direction, pending
    global score, alive, step_timer, food, food_cell
    for e in snake_entities:
        destroy(e)
    if food is not None:
        destroy(food)
    food = None
    food_cell = None

    start = GRID // 2
    snake_cells = [(start, start), (start, start - 1), (start, start - 2)]
    direction = pending = (0, 1)
    score = 0
    alive = True
    step_timer = 0.0

    snake_entities = []
    for i, cell in enumerate(snake_cells):
        col = rgb(150, 255, 130) if i == 0 else rgb(40, 190, 70)
        snake_entities.append(
            Entity(model='cube', scale=0.92, position=world_pos(cell), color=col))

    score_text.text = 'Score: 0'
    status_text.text = ''
    status_sub.text = ''
    spawn_food()


def step():
    global direction, pending, score, food, food_cell
    direction = pending
    hx, hz = snake_cells[0]
    dx, dz = direction
    nx, nz = hx + dx, hz + dz

    eats = (nx, nz) == food_cell
    body = snake_cells[1:] if eats else snake_cells[1:-1]

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
        end_game('GAME OVER')
        return

    snake_cells.insert(0, (nx, nz))

    if eats:
        score += 1
        score_text.text = 'Score: {}   |   speed: {:.3f}s/step'.format(score, step_time())
        snake_entities.append(
            Entity(model='cube', scale=0.92, position=world_pos(snake_cells[-1]),
                   color=rgb(40, 190, 70)))
        spawn_food()
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())

    for e, cell in zip(snake_entities, snake_cells):
        e.position = world_pos(cell)
    snake_entities[0].color = rgb(150, 255, 130)


def update():
    global step_timer, last_time
    now = utime.time()
    dt = now - last_time
    last_time = now

    if food is not None:
        food.rotation_y += 120 * dt
        food.y = 0.5 + abs(utime.sin(now * 3.0)) * 0.2

    if not alive:
        return

    step_timer += dt
    if step_timer >= step_time():
        step_timer = 0.0
        step()


def input(key):
    global pending, alive
    if key == 'escape':
        application.quit()
        return
    if key == 'r':
        reset()
        return
    if alive and key in KEYMAP:
        d = KEYMAP[key]
        if d != (-direction[0], -direction[1]):
            pending = d


reset()

if __name__ == '__main__':
    app.run()
