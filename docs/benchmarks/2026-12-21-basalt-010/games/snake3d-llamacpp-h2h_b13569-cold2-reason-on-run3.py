from ursina import *
import random

GRID = 20

def grid_pos(x, z):
    return Vec3(x - GRID // 2 + 0.5, 0.5, z - GRID // 2 + 0.5)

app = Ursina()
window.title = '3D Snake'
window.size = (1100, 800)
window.color = color.rgb(20, 20, 30)

# ---------- Camera looking down at an angle ----------
camera.position = (0, 20, 17)
camera.rotation = (52, 0, 0)

# ---------- Board ----------
ground = Entity(model='square', scale=(GRID, GRID), color=color.rgb(46, 125, 50), double_sided=True)
# subtle checker pattern
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='square', scale=(1, 1), position=(grid_pos(x, z).x, 0.01, grid_pos(x, z).z),
                   color=color.rgb(56, 142, 60), double_sided=True)

wall_color = color.rgb(120, 120, 130)
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5,  GRID / 2 + 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)
Entity(model='cube', position=( GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white, font='Vera')
help_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.0, color=color.rgba(255, 255, 255, 180), font='Vera')
over_text = Text(text='GAME OVER\n\nPress R to restart',
                 origin=(0, 0), position=(0, 0.1), scale=3, color=color.red, font='Vera', enabled=False)

# ---------- Game state ----------
UP    = Vec3(0, 0, -1)
DOWN  = Vec3(0, 0, 1)
LEFT  = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

body_entities = []
food = None
cells = []
direction = RIGHT
pending = RIGHT
score = 0
delay = 0.2
timer = 0.0
game_over = False


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells]
    if not free:
        return
    x, z = random.choice(free)
    if food is None:
        food = Entity(model='cube', color=color.red, scale=0.8, position=grid_pos(x, z))
    else:
        food.position = grid_pos(x, z)


def add_segment(pos):
    e = Entity(model='cube', color=color.rgb(255, 213, 79) if not body_entities else color.rgb(129, 199, 132),
               position=grid_pos(*pos))
    body_entities.append(e)


def reset():
    global body_entities, food, cells, direction, pending, score, delay, timer, game_over
    for e in body_entities:
        destroy(e)
    if food:
        destroy(food)
    body_entities = []
    food = None
    cells = [(10, 10), (9, 10), (8, 10)]
    direction = RIGHT
    pending = RIGHT
    score = 0
    delay = 0.2
    timer = 0.0
    game_over = False
    over_text.enabled = False
    score_text.text = 'Score: 0'
    for i, c in enumerate(cells):
        add_segment(c)
    spawn_food()


def end_game():
    global game_over
    game_over = True
    over_text.enabled = True
    for e in body_entities:
        e.color = color.rgb(198, 40, 40)


def step():
    global score, delay, game_over
    # adopt pending direction if not a 180-degree reversal
    if pending != direction * -1:
        direction = pending

    hx, hz = cells[0]
    nx, nz = hx + direction.x, hz + direction.z

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    new_head = (nx, nz)
    eating = (new_head == cells[0] + direction) and food is not None and new_head == tuple(int(food.position.x + GRID // 2 - 0.5), int(food.position.z + GRID // 2 - 0.5))
    # check food by grid coords instead (robust)
    fx = int(round(food.position.x + GRID // 2 - 0.5))
    fz = int(round(food.position.z + GRID // 2 - 0.5))
    eating = (new_head == (fx, fz))

    # self collision (tail cell frees up if not eating)
    collision_cells = cells if eating else cells[:-1]
    if new_head in collision_cells:
        end_game()
        return

    cells.insert(0, new_head)
    add_segment(new_head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        delay = max(0.06, 0.2 - score * 0.004)  # gradually faster
        spawn_food()
    else:
        cells.pop()
        tail = body_entities.pop()
        destroy(tail)


def update():
    global timer
    if game_over:
        return
    timer += time.dt
    if timer >= delay:
        timer = 0.0
        step()


def input(key):
    global pending
    if key in ('up arrow', 'w'):
        pending = UP
    elif key in ('down arrow', 's'):
        pending = DOWN
    elif key in ('left arrow', 'a'):
        pending = LEFT
    elif key in ('right arrow', 'd'):
        pending = RIGHT
    elif key == 'r':
        reset()


reset()
app.run()
