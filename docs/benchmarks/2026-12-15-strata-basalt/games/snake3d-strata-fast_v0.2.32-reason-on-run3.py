from ursina import *
import random
import math

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 20, 28)
scene.clear_color = color.rgb(18, 20, 28)

camera.position = (0, 22, -18)
camera.rotation_x = 55

# ---------- board ----------
Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       color=color.rgb(45, 95, 55), y=0)

for i in range(GRID + 1):
    v = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(v, 0.011, 0),
           color=color.rgb(70, 135, 85))
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.011, v),
           color=color.rgb(70, 135, 85))

def grid_pos(cell):
    c, r = cell
    return Vec3(c - GRID / 2 + 0.5, 0.5, r - GRID / 2 + 0.5)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrow keys / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.2, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      position=(0, 0), scale=3, color=color.red, enabled=False)

# ---------- state ----------
HEAD_COLOR = color.rgb(130, 230, 130)
BODY_COLOR = color.rgb(60, 180, 90)

direction = Vec3(1, 0, 0)
pending = []
snake_cells = []
snake_entities = []
food = None
score = 0
alive = True
step_time = 0.22
timer = 0.0
t = 0.0

def spawn_food():
    global food
    occupied = set(snake_cells)
    free = [(c, r) for c in range(GRID) for r in range(GRID)
            if (c, r) not in occupied]
    if not free:
        end_game()
        return
    cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=grid_pos(cell),
                  color=color.rgb(255, 200, 40))
    food.cell = cell

def reset_game():
    global direction, pending, score, alive, step_time, timer
    global snake_cells, snake_entities, food
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
    snake_cells = []
    snake_entities = []
    start = (GRID // 2 - 1, GRID // 2)
    for i in range(3):
        cell = (start[0] - i, start[1])
        snake_cells.append(cell)
        seg = Entity(model='cube', scale=0.95, position=grid_pos(cell),
                     color=HEAD_COLOR if i == 0 else BODY_COLOR)
        snake_entities.append(seg)
    direction = Vec3(1, 0, 0)
    pending = []
    score = 0
    alive = True
    step_time = 0.22
    timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()

def end_game():
    global alive
    alive = False
    game_over_text.enabled = True
    if snake_entities:
        snake_entities[0].color = color.red

def step():
    global direction, score, alive, step_time
    if pending:
        direction = pending.pop(0)

    hc, hr = snake_cells[0]
    new_cell = (hc + int(direction.x), hr + int(direction.z))
    c, r = new_cell

    if c < 0 or c >= GRID or r < 0 or r >= GRID:
        end_game()
        return
    if new_cell in snake_cells:
        end_game()
        return

    # old head becomes body
    if snake_entities:
        snake_entities[0].color = BODY_COLOR

    head = Entity(model='cube', scale=0.95, position=grid_pos(new_cell),
                  color=HEAD_COLOR)
    snake_entities.insert(0, head)
    snake_cells.insert(0, new_cell)

    if food and new_cell == food.cell:
        score += 1
        score_text.text = 'Score: ' + str(score)
        step_time = max(0.08, step_time - 0.006)  # speed up gradually
        cell = food.cell
        destroy(food)
        food = None
        spawn_food()
    else:
        snake_cells.pop()
        snake_entities.pop().destroy()

KEYMAP = {
    'up arrow': Vec3(0, 0, 1), 'w': Vec3(0, 0, 1),
    'down arrow': Vec3(0, 0, -1), 's': Vec3(0, 0, -1),
    'left arrow': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
    'right arrow': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
}

def input(key):
    if key == 'r':
        reset_game()
        return
    if key in KEYMAP and alive:
        d = KEYMAP[key]
        last = pending[-1] if pending else direction
        if d != -last and len(pending) < 2:
            pending.append(d)

def update():
    global timer, t
    t += time.dt
    if not alive:
        return
    timer += time.dt
    if timer >= step_time:
        timer = 0.0
        step()
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + math.sin(t * 4) * 0.15

reset_game()
app.run()
