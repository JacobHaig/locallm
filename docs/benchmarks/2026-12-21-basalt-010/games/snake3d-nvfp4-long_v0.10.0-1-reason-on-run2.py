from ursina import *
from random import choice

# ---------------------------------------------------------------
#  3D SNAKE  -  single file, ursina engine
#  pip install ursina   ->   python snake3d.py
# ---------------------------------------------------------------

GRID_SIZE   = 20      # board is GRID_SIZE x GRID_SIZE cells
CELL        = 1.0     # world size of one cell
START_SPEED = 5.0     # snake cells per second at the beginning
MAX_SPEED   = 16.0    # fastest the snake will ever go
SPEED_GAIN  = 0.35    # extra cells per second for every food eaten

DIRECTIONS = {
    'up':    Vec3(0, 0, 1),
    'down':  Vec3(0, 0, -1),
    'left':  Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

KEYMAP = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}

# ---------------------------------------------------------------
#  engine
# ---------------------------------------------------------------
try:
    app = Ursina(title='3D Snake', sizes=(1280, 720), fullscreen=False, borderless=False)
except TypeError:
    try:
        app = Ursina(title='3D Snake', window_size=(1280, 720))
    except TypeError:
        app = Ursina()

try:
    window.exit_on_escape = False
except Exception:
    pass

# ---------------------------------------------------------------
#  board / walls  (board lies on the x-z plane, y is up)
# ---------------------------------------------------------------
HALF = GRID_SIZE * CELL / 2.0
WALL_H = 0.9

floor = Entity(model='cube', position=(0, -0.3, 0), scale=(GRID_SIZE * CELL, 0.6, GRID_SIZE * CELL),
               color=color.rgb(38, 82, 56), collider='box')

for c in range(GRID_SIZE):
    col = color.rgb(58, 130, 78) if c % 2 == 0 else color.rgb(50, 116, 70)
    for r in range(GRID_SIZE):
        Entity(model='cube', scale=(CELL * 0.98, 0.12, CELL * 0.98),
               position=(-HALF + (c + 0.5) * CELL, 0.06, -HALF + (r + 0.5) * CELL), color=col)

wall_mat = color.rgb(120, 130, 150)
wall_specs = [
    ((0, WALL_H / 2, -HALF - 0.25), (GRID_SIZE * CELL + 1.0, WALL_H, 0.5)),
    ((0, WALL_H / 2, HALF + 0.25), (GRID_SIZE * CELL + 1.0, WALL_H, 0.5)),
    ((-HALF - 0.25, WALL_H / 2, 0), (0.5, WALL_H, GRID_SIZE * CELL + 1.0)),
    ((HALF + 0.25, WALL_H / 2, 0), (0.5, WALL_H, GRID_SIZE * CELL + 1.0)),
]
for pos, scl in wall_specs:
    Entity(model='cube', position=pos, scale=scl, color=wall_mat, collider='box')

# ---------------------------------------------------------------
#  camera
# ---------------------------------------------------------------
CAM_DIST = HALF * 1.75
CAM_HEIGHT = HALF * 1.45


def setup_camera():
    camera.position = (0, CAM_HEIGHT, -CAM_DIST)
    try:
        camera.look_at(Vec3(0, 0, 0))
    except Exception:
        try:
            camera.rotation = (40, 0, 0)
        except Exception:
            camera.rotation_x = 40


setup_camera()

# ---------------------------------------------------------------
#  hud
# ---------------------------------------------------------------
try:
    score_text = Text(text='SCORE: 0', position=(-0.35, 0.42), scale=2, color=color.white,
                      parent=camera.ui, origin=(-0.5, 0.5))
except Exception:
    score_text = Text(text='SCORE: 0', position=(-0.35, 0.42), scale=2, color=color.white,
                      parent=camera.ui)

info_text = Text(text='ARROWS / WASD to move   -   R restart   -   ESC quit',
                 position=(0, -0.45), scale=1.2, color=color.rgba(255, 255, 255, 180),
                 parent=camera.ui, origin=(0, 0.5))

game_over_text = Text(text='', position=(0, 0), scale=3, color=color.rgb(255, 70, 70),
                      parent=camera.ui, enabled=False)

# ---------------------------------------------------------------
#  game state
# ---------------------------------------------------------------
snake_cells = []
snake_parts = []
direction = 'right'
pending = []
food_cell = None
food_entity = None
score = 0
alive = False
move_speed = START_SPEED
move_timer = 0.0
step_distance = 1.0

head_material = color.rgb(60, 220, 110)
body_material = color.rgb(30, 170, 80)


def cell_to_world(cell):
    return Vec3(-HALF + (cell[0] + 0.5) * CELL, 0.45, -HALF + (cell[1] + 0.5) * CELL)


def occupied(cell):
    return cell in snake_cells or cell == food_cell


def spawn_food():
    global food_cell, food_entity
    free = [(c, r) for c in range(GRID_SIZE) for r in range(GRID_SIZE) if not occupied((c, r))]
    if not free:
        end_game()
        return
    food_cell = choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), collider='box')
    food_entity.position = cell_to_world(food_cell) + Vec3(0, 0.15, 0)
    food_entity.enabled = True


def add_segment(at_head=True):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=body_material, collider='box')
    e.position = cell_to_world(snake_cells[0] if at_head else snake_cells[-1])
    snake_parts.append(e)
    return e


def remove_tail():
    if snake_parts:
        e = snake_parts.pop()
        destroy(e)


def clear_snake():
    global snake_cells, snake_parts
    for e in snake_parts:
        try:
            destroy(e)
        except Exception:
            pass
    snake_parts = []
    snake_cells = []


def restart():
    global score, move_speed, move_timer, direction, pending, alive, step_distance
    clear_snake()
    score = 0
    move_speed = START_SPEED
    move_timer = 0.0
    step_distance = 1.0
    direction = 'right'
    pending = []
    alive = True
    start = GRID_SIZE // 2
    snake_cells = [(start, start), (start - 1, start), (start - 2, start)]
    add_segment()
    add_segment()
    add_segment()
    for i, p in enumerate(snake_parts):
        p.position = cell_to_world(snake_cells[i])
        p.color = head_material if i == 0 else body_material
    spawn_food()
    game_over_text.enabled = False
    update_score()


def update_score():
    score_text.text = 'SCORE: {}'.format(score)


def end_game():
    global alive
    alive = False
    game_over_text.text = 'GAME OVER\npress R to restart'
    game_over_text.enabled = True


def step_forward():
    global score, move_speed, step_distance
    if not alive:
        return

    if pending:
        direction = pending.pop(0)

    delta = DIRECTIONS[direction]
    head = snake_cells[0]
    nxt = (head[0] + int(delta.x), head[1] + int(delta.z))

    if not (0 <= nxt[0] < GRID_SIZE and 0 <= nxt[1] < GRID_SIZE):
        end_game()
        return

    eating = (nxt == food_cell)
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if nxt in body_to_check:
        end_game()
        return

    snake_cells.insert(0, nxt)
    head_entity = snake_parts[0]
    head_entity.position = cell_to_world(nxt)
    add_segment(at_head=True)
    remove_tail()

    if eating:
        score += 1
        move_speed = min(MAX_SPEED, move_speed + SPEED_GAIN)
        step_distance = 1.0 / move_speed
        update_score()
        spawn_food()

    move_timer = 0.0


def update():
    global move_timer, step_distance
    dt = time.dt
    if dt > 0.1:
        dt = 0.1

    if food_entity is not None and food_entity.enabled:
        food_entity.rotation_y += dt * 90
        food_entity.y = cell_to_world(food_cell).y + 0.15 + abs(sin(time.time * 3)) * 0.15

    if not alive:
        return

    if step_distance <= 0:
        step_distance = 1.0 / move_speed

    move_timer += dt
    while move_timer >= step_distance:
        step_forward()
        if not alive:
            break
        move_timer -= step_distance


def input(key):
    if key == 'escape':
        application.quit()

    if key == 'r':
        restart()
        return

    d = KEYMAP.get(key)
    if d is None:
        return

    if not alive:
        return

    last = pending[-1] if pending else direction
    if d == last or d == OPPOSITE.get(last):
        return
    if len(pending) < 2:
        pending.append(d)


restart()
app.run()
