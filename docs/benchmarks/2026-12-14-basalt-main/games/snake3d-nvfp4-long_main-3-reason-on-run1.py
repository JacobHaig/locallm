from ursina import *
import random

GRID = 20
HALF = GRID / 2

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Scene ----------
floor = Entity(model='cube', position=(0, -0.5, 0), scale=(GRID, 1, GRID),
               color=color.rgb(40, 90, 40), texture='white_cube', texture_scale=(GRID, GRID))

wall_mat = color.rgb(80, 80, 80)
for i in range(GRID + 1):
    p = i - HALF
    Entity(model='cube', position=(p, 0.25, -HALF - 0.5), scale=(1, 1.5, 1), color=wall_mat)
    Entity(model='cube', position=(p, 0.25, HALF + 0.5), scale=(1, 1.5, 1), color=wall_mat)
    Entity(model='cube', position=(-HALF - 0.5, 0.25, p), scale=(1, 1.5, 1), color=wall_mat)
    Entity(model='cube', position=(HALF + 0.5, 0.25, p), scale=(1, 1.5, 1), color=wall_mat)

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgba(200, 200, 255, 255))

camera.position = (0, 24, -18)
camera.rotation = (52, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.6,
                  origin=(-0.5, 0.5), color=color.white)
speed_text = Text(text='', position=(-0.87, 0.38), scale=1.2,
                  origin=(-0.5, 0.5), color=color.light_gray)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      scale=3, color=color.red, enabled=False)

# ---------- Game state ----------
snake_cells = []      # list of (x, y) grid coords, head first
snake_bodies = []     # matching entities, head first
direction = (1, 0)
pending_dir = (1, 0)
food = None
food_pos = None
score = 0
step_interval = 0.22
step_timer = 0.0
game_over = False


def cell_to_world(cx, cy):
    return (cx - HALF + 0.5, 0.0, cy - HALF + 0.5)


def make_segment(cx, cy, head=False):
    e = Entity(model='cube', scale=0.9,
               position=cell_to_world(cx, cy),
               color=color.lime if head else color.green)
    return e


def free_cells():
    occupied = set(snake_cells)
    return [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]


def spawn_food():
    global food, food_pos
    cells = free_cells()
    if not cells:
        end_game()
        return
    food_pos = random.choice(cells)
    if food is None:
        food = Entity(model='cube', scale=0.8, position=cell_to_world(*food_pos),
                      color=color.red)
    else:
        food.position = cell_to_world(*food_pos)


def restart():
    global snake_cells, snake_bodies, direction, pending_dir
    global score, step_interval, step_timer, game_over
    for e in snake_bodies:
        destroy(e)
    snake_cells = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    snake_bodies = []
    for i, (cx, cy) in enumerate(snake_cells):
        snake_bodies.append(make_segment(cx, cy, head=(i == 0)))
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    step_interval = 0.22
    step_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    spawn_food()
    update_ui()


def update_ui():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {1.0 / step_interval:.1f} cells/s'


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True


def step():
    global direction, pending_dir, score, step_interval
    global snake_cells, snake_bodies

    # apply pending direction if it isn't a reversal
    if (pending_dir[0] != -direction[0] or pending_dir[1] != -direction[1]):
        direction = pending_dir

    hx, hy = snake_cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return

    eating = ((nx, ny) == food_pos)

    # self collision (tail moves away unless we grow)
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if (nx, ny) in body_to_check:
        end_game()
        return

    # move snake
    snake_cells.insert(0, (nx, ny))
    new_head = make_segment(nx, ny, head=True)
    snake_bodies.insert(0, new_head)

    if eating:
        score += 1
        step_interval = max(0.07, step_interval - 0.008)
        spawn_food()
    else:
        snake_cells.pop()
        old = snake_bodies.pop()
        destroy(old)

    # visual updates
    for i, e in enumerate(snake_bodies):
        e.position = cell_to_world(*snake_cells[i])
    update_ui()


def input(key):
    global pending_dir
    if key in ('up arrow', 'w'):
        pending_dir = (0, 1)
    elif key in ('down arrow', 's'):
        pending_dir = (0, -1)
    elif key in ('left arrow', 'a'):
        pending_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        pending_dir = (1, 0)
    elif key == 'r':
        restart()


def update():
    global step_timer
    if food is not None:
        food.rotation_y += time.dt * 90
        food.y = 0.1 + abs(sin(time.time() * 4)) * 0.2
    if game_over:
        return
    step_timer += time.dt
    if step_timer >= step_interval:
        step_timer -= step_interval
        step()


restart()
app.run()
