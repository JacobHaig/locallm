from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2.0
START_INTERVAL = 0.22   # seconds per step
MIN_INTERVAL = 0.07     # fastest speed
SPEED_FACTOR = 0.95

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = Vec3(0, 22, -24)
camera.look_at(Vec3(0, 0, 0))

# ---------- environment ----------
floor = Entity(model='plane', scale=GRID, color=color.rgb(30, 36, 48),
               position=Vec3(0, 0, 0))

wall_color = color.rgb(120, 130, 150)
wall_h = 1.0
walls = [
    Entity(model='cube', scale=(GRID + 2, wall_h, 1), position=(0, wall_h / 2,  HALF + 1), color=wall_color),
    Entity(model='cube', scale=(GRID + 2, wall_h, 1), position=(0, wall_h / 2, -HALF - 1), color=wall_color),
    Entity(model='cube', scale=(1, wall_h, GRID + 2), position=( HALF + 1, wall_h / 2, 0), color=wall_color),
    Entity(model='cube', scale=(1, wall_h, GRID + 2), position=(-HALF - 1, wall_h / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
gameover_text = Text(text='GAME OVER\nPress R to restart',
                     origin=(0, 0), scale=2, color=color.rgb(231, 76, 60), enabled=False)

# ---------- game state ----------
snake_cells = []      # list of (x, z), index 0 = head
snake_entities = []
direction = (0, 1)    # (dx, dz)
pending = []          # queued turns
food_cell = None
food_entity = None
score = 0
interval = START_INTERVAL
timer = 0.0
game_over = False


def world_pos(cell):
    return Vec3(cell[0] - HALF, 0.5, cell[1] - HALF)


def is_reverse(a, b):
    return (a[0] == -b[0]) and (a[1] == -b[1])


def spawn_food():
    global food_cell, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        die(win=True)
        return
    food_cell = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.85,
                         color=color.rgb(231, 76, 60),
                         position=world_pos(food_cell))


def add_segment(cell, is_head=False):
    if is_head:
        c = color.rgb(46, 204, 113)
        snake_cells.insert(0, cell)
        e = Entity(model='cube', scale=0.98, color=c, position=world_pos(cell))
        snake_entities.insert(0, e)
    else:
        snake_cells.append(cell)
        snake_entities.append(Entity(model='cube', scale=0.95,
                                     color=color.rgb(39, 160, 90),
                                     position=world_pos(cell)))


def reset():
    global snake_cells, snake_entities, direction, pending, food_cell, food_entity
    global score, interval, timer, game_over

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_cells = []
    snake_entities = []
    direction = (0, 1)
    pending = []
    score = 0
    interval = START_INTERVAL
    timer = 0.0
    game_over = False

    mid = GRID // 2
    add_segment((mid, mid), is_head=True)
    add_segment((mid, mid - 1))
    add_segment((mid, mid - 2))

    spawn_food()
    score_text.text = 'Score: 0'
    gameover_text.enabled = False


def die(win=False):
    global game_over
    game_over = True
    gameover_text.text = ('YOU WIN!\nPress R to restart' if win
                          else 'GAME OVER\nPress R to restart')
    gameover_text.enabled = True


def enqueue_turn(d):
    last = pending[-1] if pending else direction
    if d == last or is_reverse(d, last):
        return
    if len(pending) < 2:
        pending.append(d)


def step():
    global direction, score, interval, timer

    # apply a queued turn
    if pending:
        d = pending.pop(0)
        if not is_reverse(d, direction):
            direction = d

    hx, hz = snake_cells[0]
    new_head = (hx + direction[0], hz + direction[1])

    # wall collision
    nx, nz = new_head
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        die()
        return

    eating = (new_head == food_cell)

    # self collision (tail cell is safe if not growing)
    cells_to_check = snake_cells[:-1] if not eating else snake_cells
    if new_head in cells_to_check:
        die()
        return

    add_segment(new_head, is_head=True)

    if eating:
        score += 1
        interval = max(MIN_INTERVAL, interval * SPEED_FACTOR)
        score_text.text = 'Score: %d' % score
        spawn_food()
        if game_over:
            return
    else:
        tail = snake_entities.pop()
        destroy(tail)
        snake_cells.pop()

    # subtle food animation is handled by Ursina's update loop below
    if food_entity:
        food_entity.rotation_y += time.dt * 90


def handle_input():
    if held_keys['up arrow'] or held_keys['w']:
        enqueue_turn((0, 1))
    elif held_keys['down arrow'] or held_keys['s']:
        enqueue_turn((0, -1))
    elif held_keys['left arrow'] or held_keys['a']:
        enqueue_turn((-1, 0))
    elif held_keys['right arrow'] or held_keys['d']:
        enqueue_turn((1, 0))


def update():
    global timer
    if game_over:
        return
    handle_input()
    timer += time.dt
    while timer >= interval and not game_over:
        timer -= interval
        step()


def input(key):
    if key == 'r':
        reset()


reset()
app.run()
