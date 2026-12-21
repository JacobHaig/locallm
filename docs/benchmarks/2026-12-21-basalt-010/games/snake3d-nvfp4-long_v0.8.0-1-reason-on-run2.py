from ursina import *
import random

GRID_SIZE = 20
HALF = (GRID_SIZE - 1) / 2


def cell_pos(cx, cz):
    return Vec3(cx - HALF, 0.5, cz - HALF)


# ---------------- Setup ----------------
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
scene.color = color.rgb(25, 25, 40)

# Camera looking down at an angle
camera.position = (0, 26, -24)
camera.rotation = (47, 0, 0)

# Floor
floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               position=(0, 0, 0), color=color.rgb(45, 75, 45))

# Grid lines
for i in range(GRID_SIZE + 1):
    x = -HALF - 0.5 + i
    Entity(model='cube', scale=(0.04, 0.02, GRID_SIZE + 1),
           position=(x, 0.02, 0), color=color.rgba(255, 255, 255, 90))
    Entity(model='cube', scale=(GRID_SIZE + 1, 0.02, 0.04),
           position=(0, 0.02, x), color=color.rgba(255, 255, 255, 90))

# Walls
wall_mat = color.rgba(90, 130, 220, 130)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.2, 0.5), position=(0, 0.6, HALF + 0.75), color=wall_mat)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.2, 0.5), position=(0, 0.6, -HALF - 0.75), color=wall_mat)
Entity(model='cube', scale=(0.5, 1.2, GRID_SIZE + 1), position=(HALF + 0.75, 0.6, 0), color=wall_mat)
Entity(model='cube', scale=(0.5, 1.2, GRID_SIZE + 1), position=(-HALF - 0.75, 0.6, 0), color=wall_mat)

# Food
food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red,
              position=cell_pos(0, 0))

# UI
score_text = Text(text='', position=(0, 0.45), origin=(0, 0),
                  scale=1.6, color=color.white)
over_text = Text(text='', position=(0, 0), origin=(0, 0),
                 scale=2, color=color.rgb(255, 60, 60), enabled=False)

# ---------------- Game state ----------------
cells = []          # list of (cx, cz), head first
segments = []       # list of Entities
direction = (-1, 0)
next_direction = direction
food_cell = (0, 0)
score = 0
timer = 0.25
acc = 0.0
game_over = False


def spawn_food():
    global food_cell
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in cells]
    if not free:
        return
    food_cell = random.choice(free)
    food.position = cell_pos(*food_cell)


def new_game():
    global cells, segments, direction, next_direction
    global score, timer, acc, game_over
    for s in segments:
        destroy(s)
    segments = []
    cells = [(10, 10), (9, 10), (8, 10)]
    direction = (-1, 0)
    next_direction = direction
    score = 0
    timer = 0.25
    acc = 0.0
    game_over = False
    over_text.enabled = False
    for i, c in enumerate(cells):
        col = color.rgb(120, 255, 120) if i == 0 else color.green
        segments.append(Entity(model='cube', position=cell_pos(*c),
                               scale=(0.92, 0.92, 0.92), color=col))
    spawn_food()
    update_score_text()


def update_score_text():
    score_text.text = f'Score: {score}'


def end_game():
    global game_over
    game_over = True
    over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    over_text.enabled = True


def handle_input():
    global next_direction
    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        d = (0, -1)
    elif held_keys['right arrow'] or held_keys['d']:
        d = (1, 0)
    elif held_keys['left arrow'] or held_keys['a']:
        d = (-1, 0)
    if d is None:
        return
    # block reversing into yourself
    if d[0] == -direction[0] and d[1] == -direction[1]:
        return
    next_direction = d


def step():
    global direction, score, timer, game_over
    direction = next_direction
    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    hit_wall = not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE)
    hit_self = (nx, nz) in cells
    if hit_wall or hit_self:
        end_game()
        return

    if (nx, nz) == food_cell:
        tail = segments[-1]
        segments.append(Entity(model='cube', position=tail.position,
                               scale=tail.scale, color=color.green))
        score += 1
        timer = max(0.07, 0.25 - score * 0.005)
        update_score_text()
        spawn_food()
    else:
        tail = segments.pop()
        tail.position = cell_pos(nx, nz)
        segments.append(tail)

    cells.insert(0, (nx, nz))
    cells.pop()
    segments[0].position = cell_pos(nx, nz)


def update():
    global acc
    if held_keys['escape']:
        application.quit()

    if game_over:
        if held_keys['r']:
            new_game()
        return

    handle_input()

    # animate food
    food.rotation_y += time.dt * 120
    food.y = 0.5 + abs(sin(time.time() * 4)) * 0.3

    acc += time.dt
    if acc >= timer:
        acc = 0
        step()


new_game()
app.run()
