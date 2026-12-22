from ursina import *

GRID = 20
CELL_SIZE = 1.0


def grid_pos(cx, cy):
    return Vec3((cx - GRID / 2 + 0.5) * CELL_SIZE, 0, (cy - GRID / 2 + 0.5) * CELL_SIZE)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# --- scene ---
EditorCamera(active=False)
Camera(position=(0, 19, -16), rotation_x=52, rotation_y=0, fov=60)
DirectionalLight(position=(0, 10, -5))

floor = Entity(model='cube', scale=(GRID + 1, 0.5, GRID + 1), y=-0.4,
               color=color.rgb(40, 70, 40))

# checker-ish grid lines
for i in range(GRID + 1):
    p = (i - GRID / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.01, GRID), position=(p, -0.14, 0),
           color=color.rgb(60, 95, 60))
    Entity(model='cube', scale=(GRID, 0.01, 0.03), position=(0, -0.14, p),
           color=color.rgb(60, 95, 60))

# walls
wall_h = 0.8
for wpos, wscale in [((0, wall_h / 2 - 0.15, -GRID / 2 - 0.25), (GRID + 1, wall_h, 0.5)),
                     ((0, wall_h / 2 - 0.15, GRID / 2 + 0.25), (GRID + 1, wall_h, 0.5)),
                     ((-GRID / 2 - 0.25, wall_h / 2 - 0.15, 0), (0.5, wall_h, GRID + 1)),
                     ((GRID / 2 + 0.25, wall_h / 2 - 0.15, 0), (0.5, wall_h, GRID + 1))]:
    Entity(model='cube', scale=wscale, position=wpos, color=color.rgb(90, 90, 110))

score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, color=color.white, origin=(-0.5, 0.5))
gameover_text = Text(text='GAME OVER\n\nPress R to restart', position=(0, 0), scale=2.4,
                     color=color.rgb(255, 60, 60), origin=(0, 0), visible=False)

# --- game state ---
cells = []        # list of (x, y) grid coords, head first
bodies = []       # list of Entities, head first
direction = (1, 0)
pending_dir = (1, 0)
food = None
food_cell = None
score = 0
move_delay = 0.22
timer = 0.0
game_over = False


def spawn_food():
    global food, food_cell
    if food:
        destroy(food)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in cells]
    if not free:
        return  # board full -> win state effectively
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=color.rgb(230, 50, 50),
                  position=grid_pos(*food_cell))
    food.y = 0.4 + 0.4
    animate(food, 'y', food.y + 0.3, duration=0.6, curve=curve.sin,
            loop=True)


def reset():
    global cells, bodies, direction, pending_dir, food, food_cell
    global score, move_delay, timer, game_over
    for e in bodies:
        destroy(e)
    if food:
        destroy(food)
    cells = []
    bodies = []
    cy = GRID // 2
    for i in range(3):
        cx = GRID // 2 - i
        cells.append((cx, cy))
        seg = Entity(model='cube', scale=0.9, position=grid_pos(cx, cy),
                     color=color.rgb(60, 220, 80) if i == 0 else color.rgb(30, 160, 60))
        seg.y = 0.45
        bodies.append(seg)
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    move_delay = 0.22
    timer = move_delay
    game_over = False
    gameover_text.visible = False
    spawn_food()


def game_over_now():
    global game_over
    game_over = True
    gameover_text.visible = True


def step():
    global direction, score, move_delay, cells, bodies
    direction = pending_dir
    hx, hy = cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        game_over_now()
        return

    eating = (food_cell is not None and (nx, ny) == food_cell)

    # self collision (tail cell is safe if not eating)
    body_to_check = cells if eating else cells[:-1]
    if (nx, ny) in body_to_check:
        game_over_now()
        return

    # add new head
    head = Entity(model='cube', scale=0.9, position=grid_pos(nx, ny),
                  color=color.rgb(80, 255, 100))
    head.y = 0.45
    bodies.insert(0, head)
    cells.insert(0, (nx, ny))

    if eating:
        score += 1
        move_delay = max(0.08, move_delay * 0.95)  # gradual speed up
        spawn_food()
    else:
        last_body = bodies.pop()
        destroy(last_body)
        cells.pop()


def update():
    global timer
    if game_over:
        return
    score_text.text = f'Score: {score}'
    if food:
        food.rotation_y += time.dt * 90
    timer -= time.dt
    if timer <= 0:
        timer = move_delay
        step()


KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    global pending_dir, game_over
    if key == 'r':
        reset()
        return
    if key in KEYMAP and not game_over:
        nd = KEYMAP[key]
        # ignore exact reverse of current direction
        if nd[0] == -direction[0] and nd[1] == -direction[1]:
            return
        pending_dir = nd


reset()
app.run()
