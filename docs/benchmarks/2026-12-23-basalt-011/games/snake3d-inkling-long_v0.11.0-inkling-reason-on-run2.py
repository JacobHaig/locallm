from ursina import *
from random import choice
from math import sin

app = Ursina()
window.title = '3D Snake'

GRID = 20
HALF = GRID / 2.0

background_color = color.rgb(16, 18, 26)

camera.position = (0, 17.5, -13)
camera.look_at(Vec3(0, 0, 0.5))
camera.fov = 55

AmbientLight(color=color.rgb(115, 120, 140))
DirectionalLight(rotation=(55, -55, 0), color=color.white)

# ---------- world ----------
Entity(model='cube', scale=(80, 0.1, 80), y=-0.12, color=color.rgb(12, 14, 20))
Entity(model='cube', scale=(GRID, 0.1, GRID), y=-0.05, color=color.rgb(27, 36, 50))

for i in range(GRID + 1):
    p = i - HALF
    Entity(model='cube', scale=(GRID, 0.03, 0.05), position=(0, 0.005, p), color=color.rgb(48, 60, 80))
    Entity(model='cube', scale=(0.05, 0.03, GRID), position=(p, 0.005, 0), color=color.rgb(48, 60, 80))

wall_color = color.rgb(150, 160, 185)
Entity(model='cube', scale=(GRID + 0.4, 0.7, 0.3), position=(0, 0.35, HALF + 0.15), color=wall_color)
Entity(model='cube', scale=(GRID + 0.4, 0.7, 0.3), position=(0, 0.35, -HALF - 0.15), color=wall_color)
Entity(model='cube', scale=(0.3, 0.7, GRID + 0.4), position=(HALF + 0.15, 0.35, 0), color=wall_color)
Entity(model='cube', scale=(0.3, 0.7, GRID + 0.4), position=(-HALF - 0.15, 0.35, 0), color=wall_color)

# ---------- UI ----------
score_text = Text(parent=camera.ui, text='Score: 0', position=(0, 0.42), scale=2.4, color=color.rgb(255, 230, 120))
hint_text = Text(parent=camera.ui, text='Arrows / WASD to steer   |   R to restart', position=(0, -0.44), scale=1.4, color=color.rgb(170, 178, 195))
game_over_text = Text(parent=camera.ui, text='', position=(0, 0.02), scale=3.6, color=color.rgb(255, 95, 95), visible=False)

# ---------- state ----------
snake = []
segments = []
food_cell = None
food_entity = None
score = 0
game_over = False
step_timer = 0.0
dir_x, dir_z = 1, 0
pending_dirs = []
head_color = color.rgb(150, 255, 150)
body_color = color.rgb(45, 190, 90)
base_step = 0.21
min_step = 0.07

def cell_to_world(c, r):
    return Vec3(c - HALF + 0.5, 0.45, r - HALF + 0.5)

def make_segment():
    return Entity(model='cube', scale=0.86, y=0.45, color=body_color)

def spawn_food():
    global food_cell, food_entity
    occupied = set(snake)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    if food_entity:
        destroy(food_entity)
        food_entity = None
    if not free:
        food_cell = None
        return
    food_cell = choice(free)
    food_entity = Entity(model='cube', scale=0.62, position=cell_to_world(*food_cell), color=color.rgb(255, 70, 70))

def update_score():
    score_text.text = f'Score: {score}'

def update_snake_visuals():
    for i, seg in enumerate(segments):
        seg.position = cell_to_world(*snake[i])
        seg.color = head_color if i == 0 else body_color

def reset():
    global snake, segments, food_cell, food_entity, score, game_over, step_timer, dir_x, dir_z, pending_dirs
    for s in segments:
        destroy(s)
    segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    for _ in snake:
        segments.append(make_segment())
    score = 0
    game_over = False
    step_timer = 0.0
    dir_x, dir_z = 1, 0
    pending_dirs = []
    update_snake_visuals()
    spawn_food()
    update_score()
    game_over_text.visible = False

def end_game(msg):
    global game_over
    game_over = True
    game_over_text.text = f'{msg}\nScore: {score}\nPress R to restart'
    game_over_text.visible = True

def step():
    global dir_x, dir_z, snake, score
    if pending_dirs:
        dir_x, dir_z = pending_dirs.pop(0)
    head = snake[0]
    new_head = (head[0] + dir_x, head[1] + dir_z)
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game('GAME OVER')
        return
    eating = (new_head == food_cell)
    body = snake if eating else snake[:-1]
    if new_head in body:
        end_game('GAME OVER')
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        update_score()
        spawn_food()
        if food_cell is None:
            update_snake_visuals()
            end_game('YOU WIN!')
            return
    else:
        snake.pop()
    while len(segments) < len(snake):
        segments.append(make_segment())
    update_snake_visuals()

def key_pressed(key):
    global pending_dirs
    mapping = {
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
    }
    if key in mapping:
        d = mapping[key]
        last = pending_dirs[-1] if pending_dirs else (dir_x, dir_z)
        if (d[0] == -last[0] and d[1] == -last[1]) or d == last:
            return
        if len(pending_dirs) < 3:
            pending_dirs.append(d)
    elif key == 'r':
        reset()

def update():
    global step_timer
    if food_entity:
        food_entity.rotation_y += time.dt * 2.5
        food_entity.y = 0.45 + sin(time.time * 4) * 0.12
    if not game_over:
        step_timer += time.dt
        step_time = max(min_step, base_step - score * 0.012)
        while step_timer >= step_time:
            step_timer -= step_time
            step()
            if game_over:
                break

reset()
app.run()
