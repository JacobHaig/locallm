from ursina import *
import random

GRID = 20
START_SPEED = 0.20
MIN_SPEED = 0.07
SPEEDUP = 0.004

app = Ursina()
window.title = 'Snake 3D'
window.color = color.rgb(18, 20, 28)
scene.background_color = color.rgb(18, 20, 28)

camera.position = (0, 24, 18)
camera.rotation_x = 53

# ---------- board ----------
def world_pos(gx, gz):
    return Vec3(gx - (GRID - 1) / 2, 0, gz - (GRID - 1) / 2)

for gx in range(GRID):
    for gz in range(GRID):
        c = color.rgb(58, 60, 72) if (gx + gz) % 2 == 0 else color.rgb(44, 46, 58)
        p = world_pos(gx, gz)
        Entity(model='cube', scale=(1, 0.1, 1), position=(p.x, -0.05, p.z), color=c)

wall_color = color.rgb(90, 95, 115)
Entity(model='cube', position=(0, 0.5, -10.5), scale=(22, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, 10.5), scale=(22, 1, 1), color=wall_color)
Entity(model='cube', position=(-10.5, 0.5, 0), scale=(1, 1, 22), color=wall_color)
Entity(model='cube', position=(10.5, 0.5, 0), scale=(1, 1, 22), color=wall_color)

# ---------- UI ----------
score_text = Text(default='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
hint_text = Text(default='Arrows / WASD to steer', position=(-0.85, -0.45),
                 scale=1.1, color=color.rgba(255, 255, 255, 140), origin=(-0.5, 0.5))
game_over_text = Text(default='GAME OVER\nPress R to restart', position=(0, 0),
                      scale=2.6, color=color.rgb(255, 80, 80), origin=(0, 0), visible=False)

# ---------- game state ----------
direction = (1, 0)
dir_queue = []
segments = []
snake_entities = []
food = None
food_cell = (0, 0)
score = 0
alive = True
move_timer = 0.0
move_interval = START_SPEED

def make_snake_entity(gx, gz, is_head):
    p = world_pos(gx, gz)
    e = Entity(model='cube', scale=0.9, position=(p.x, 0.5, p.z),
               color=color.rgb(60, 220, 90) if is_head else color.rgb(30, 150, 70))
    return e

def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in segments]
    if not free:
        game_over()
        return
    food_cell = random.choice(free)
    if food:
        destroy(food)
    p = world_pos(*food_cell)
    food = Entity(model='cube', scale=0.7, position=(p.x, 0.6, p.z), color=color.rgb(255, 90, 60))

def reset_game():
    global direction, dir_queue, segments, snake_entities, food, food_cell
    global score, alive, move_timer, move_interval
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
    direction = (1, 0)
    dir_queue = []
    segments = [(10, 10), (9, 10), (8, 10)]
    snake_entities = []
    for i, (gx, gz) in enumerate(segments):
        snake_entities.append(make_snake_entity(gx, gz, i == 0))
    score = 0
    alive = True
    move_timer = 0.0
    move_interval = START_SPEED
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    hint_text.visible = True
    spawn_food()

def game_over():
    global alive
    alive = False
    game_over_text.visible = True
    hint_text.visible = False

def step():
    global direction, score, move_interval
    if dir_queue:
        direction = dir_queue.pop(0)

    hx, hz = segments[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over()
        return

    eating = ((nx, nz) == food_cell)
    body = segments if eating else segments[:-1]
    if (nx, nz) in body:
        game_over()
        return

    segments.insert(0, (nx, nz))
    snake_entities.insert(0, make_snake_entity(nx, nz, True))
    if len(snake_entities) > 1:
        snake_entities[1].color = color.rgb(30, 150, 70)
    if not eating:
        destroy(snake_entities.pop())
    else:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_SPEED, move_interval - SPEEDUP)
        spawn_food()

def input(key):
    global alive
    if key == 'r':
        reset_game()
        return
    dirs = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs and alive:
        nd = dirs[key]
        last = dir_queue[-1] if dir_queue else direction
        if not (nd[0] == -last[0] and nd[1] == -last[1]) and len(dir_queue) < 2:
            dir_queue.append(nd)

def update():
    global move_timer
    if not alive:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.6 + sin(time.time() * 3) * 0.15

reset_game()
app.run()
