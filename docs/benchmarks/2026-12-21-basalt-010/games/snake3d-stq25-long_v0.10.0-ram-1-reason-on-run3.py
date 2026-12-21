from ursina import *
import random

GRID = 20
CENTER = (GRID - 1) / 2

def world_pos(cell):
    return Vec3(cell[0] - CENTER, 0.5, cell[1] - CENTER)

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# ---------- camera & lighting ----------
camera.position = (0, 22, 26)
camera.rotation = (43, 0, 0)
DirectionalLight(rotation=(50, -30, 0), color=color.color(0, 0, 0.7))
AmbientLight(color=color.color(0, 0, 0.45))

# ---------- board ----------
board = Entity(model='plane', scale=GRID, texture='white_cube',
               texture_scale=(GRID, GRID), color=color.azure.tint(0.35))

for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(p, 0.02, 0), color=color.light_gray)
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.02, p), color=color.light_gray)

# low border walls
wall_color = color.brown
half = GRID / 2
for pos, scale in [((0, 0.25, -half - 0.25), (GRID + 1, 0.5, 0.5)),
                   ((0, 0.25,  half + 0.25), (GRID + 1, 0.5, 0.5)),
                   ((-half - 0.25, 0.25, 0), (0.5, 0.5, GRID + 1)),
                   (( half + 0.25, 0.25, 0), (0.5, 0.5, GRID + 1))]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

# ---------- UI ----------
score_text = Text('Score: 0', position=(0, 0.42, 0), scale=2, color=color.white)
over_text = Text('GAME OVER\npress R to restart', position=(0, 0.25, 0),
                 scale=2, color=color.red)
over_text.enabled = False

# ---------- game state ----------
snake = []
segments = []
dir_ = (1, 0)
next_dir = (1, 0)
food_pos = (0, 0)
score = 0
alive = True
step_timer = 0

food = Entity(model='cube', scale=0.7, color=color.red)

def spawn_food():
    global food_pos
    taken = set(snake)
    free = [c for c in ((x, z) for x in range(GRID) for z in range(GRID)) if c not in taken]
    food_pos = random.choice(free)
    food.position = world_pos(food_pos)

def make_segment(cell, head=False):
    return Entity(model='cube', scale=0.9, position=world_pos(cell),
                  color=color.green if head else color.lime)

def reset():
    global snake, dir_, next_dir, score, alive, step_timer
    for e in segments:
        destroy(e)
    segments.clear()
    snake = [(10, 10), (9, 10), (8, 10)]
    dir_ = (1, 0)
    next_dir = (1, 0)
    score = 0
    alive = True
    step_timer = 0
    for i, cell in enumerate(snake):
        segments.append(make_segment(cell, head=(i == 0)))
    spawn_food()
    score_text.text = 'Score: 0'
    over_text.enabled = False

def game_over():
    global alive
    alive = False
    over_text.enabled = True
    for e in segments:
        e.color = color.red

def do_step():
    global dir_, snake, segments, score
    dir_ = next_dir
    head = (snake[0][0] + dir_[0], snake[0][1] + dir_[1])
    eating = (head == food_pos)
    body = snake if eating else snake[:-1]
    hx, hz = head
    if hx < 0 or hx >= GRID or hz < 0 or hz >= GRID or head in body:
        game_over()
        return
    snake.insert(0, head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        segments.append(make_segment(head, head=False))
        spawn_food()
    else:
        snake.pop()
    for i, e in enumerate(segments):
        e.position = world_pos(snake[i])

def update():
    global step_timer
    if not alive:
        if held_keys['r']:
            reset()
        return

    food.rotation_y += time.dt * 120

    # steering (WASD + arrow keys)
    cands = []
    if held_keys['w'] or held_keys['up arrow']:
        cands.append((0, -1))
    if held_keys['s'] or held_keys['down arrow']:
        cands.append((0, 1))
    if held_keys['a'] or held_keys['left arrow']:
        cands.append((-1, 0))
    if held_keys['d'] or held_keys['right arrow']:
        cands.append((1, 0))
    for c in cands:
        if c != (-dir_[0], -dir_[1]) and c != next_dir:
            next_dir = c
            break

    # step movement, speed increases with score
    step_timer += time.dt
    interval = max(0.06, 0.22 - score * 0.004)
    if step_timer >= interval:
        step_timer = 0
        do_step()

reset()
app.run()
