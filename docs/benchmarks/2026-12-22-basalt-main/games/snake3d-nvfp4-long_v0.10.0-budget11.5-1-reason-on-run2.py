from ursina import *
import random

GRID = 20
HALF = GRID / 2.0

app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 22, 18)
camera.rotation = (52, 0, 0)

# --- Board visuals ---
floor = Entity(model='cube', scale=(GRID, 0.5, GRID), y=-0.25,
               color=color.rgb(34, 90, 55))

# subtle checker tiles
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(x - HALF + 0.5, 0.02, z - HALF + 0.5),
                   color=color.rgb(40, 100, 62))

# border walls (visual only)
wall_col = color.rgb(120, 90, 60)
Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.3), y=0.3, z=-HALF - 0.15, color=wall_col)
Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.3), y=0.3, z=HALF + 0.15, color=wall_col)
Entity(model='cube', scale=(0.3, 0.6, GRID + 0.6), y=0.3, x=-HALF - 0.15, color=wall_col)
Entity(model='cube', scale=(0.3, 0.6, GRID + 0.6), y=0.3, x=HALF + 0.15, color=wall_col)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.44), scale=2.2,
                  color=color.white, font='Consolas')
gameover_text = Text(text='GAME OVER\nPress R to restart',
                     origin=(0, 0), position=(0, 0), scale=3,
                     color=color.rgb(255, 80, 80), visible=False)

# --- Game state ---
snake_cells = []
seg_entities = []
dir_vec = Vec2(1, 0)
pending = Vec2(1, 0)
food = None
food_pos = (0, 0)
score = 0
step_interval = 0.18
timer = 0.0
game_over = False


def cell_pos(c):
    return Vec3(c[0] - HALF + 0.5, 0.5, c[1] - HALF + 0.5)


def add_segment_entity(is_head):
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
               color=color.rgb(80, 220, 90) if is_head else color.rgb(40, 170, 70))
    seg_entities.append(e)
    return e


def spawn_food():
    global food_pos, food
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.rgb(255, 200, 40))
    food.position = cell_pos(food_pos)


def reset():
    global snake_cells, dir_vec, pending, score, step_interval
    global timer, game_over, food
    for e in seg_entities:
        destroy(e)
    seg_entities.clear()
    if food is not None:
        destroy(food)
        food = None

    snake_cells = [(10, 10), (9, 10), (8, 10)]
    dir_vec = Vec2(1, 0)
    pending = Vec2(1, 0)
    score = 0
    step_interval = 0.18
    timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    gameover_text.visible = False

    for i, c in enumerate(snake_cells):
        e = add_segment_entity(i == 0)
        e.position = cell_pos(c)
    spawn_food()


def step():
    global dir_vec, score, step_interval, game_over

    dir_vec = pending
    hx, hz = snake_cells[0]
    nx, nz = hx + int(dir_vec.x), hz + int(dir_vec.y)

    eating = (nx, nz) == food_pos
    body_to_check = snake_cells if eating else snake_cells[:-1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in body_to_check:
        game_over = True
        gameover_text.visible = True
        return

    snake_cells.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_interval = max(0.06, 0.18 - score * 0.006)
        add_segment_entity(False)
        spawn_food()
    else:
        snake_cells.pop()

    for i, e in enumerate(seg_entities):
        e.color = color.rgb(80, 220, 90) if i == 0 else color.rgb(40, 170, 70)
        e.position = cell_pos(snake_cells[i])


def handle_input():
    global pending
    candidate = None
    if held_keys['up arrow'] or held_keys['w']:
        candidate = Vec2(0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        candidate = Vec2(0, 1)
    elif held_keys['right arrow'] or held_keys['d']:
        candidate = Vec2(1, 0)
    elif held_keys['left arrow'] or held_keys['a']:
        candidate = Vec2(-1, 0)

    if candidate is not None:
        if candidate.x == -dir_vec.x and candidate.y == -dir_vec.y:
            return  # no 180-degree turns
        pending = candidate


def update():
    global timer

    if food is not None:
        food.rotation_y += 120 * time.dt
        food.y = 0.55 + 0.15 * abs(sin(time.time * 4))

    if game_over:
        if held_keys['r']:
            reset()
        return

    handle_input()

    timer += time.dt
    while timer >= step_interval and not game_over:
        timer -= step_interval
        step()


reset()
app.run()
