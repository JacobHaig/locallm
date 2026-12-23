from ursina import *
import random
import math

# ---------------- constants ----------------
GRID = 20
BASE_INTERVAL = 0.16   # seconds per step at start
MIN_INTERVAL = 0.05    # fastest possible interval
SPEED_STEP = 0.006     # interval reduction per food eaten

# ---------------- app / scene ----------------
app = Ursina()
Sky(color=color.rgb(18, 22, 38))

camera.position = (0, 20, -15)
camera.rotation_x = 55

DirectionalLight(direction=(0.3, -1, 0.2), intensity=0.8)
AmbientLight(color=color.rgb(70, 70, 70), intensity=0.8)

# ---------------- board ----------------
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(30, 70, 40), y=0)

wall_color = color.rgb(170, 150, 80)
Entity(model='cube', scale=(GRID + 1.5, 0.8, 0.5), position=(0, 0.4, GRID / 2 + 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1.5, 0.8, 0.5), position=(0, 0.4, -GRID / 2 - 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 0.8, GRID + 1.5), position=(GRID / 2 + 0.25, 0.4, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 0.8, GRID + 1.5), position=(-GRID / 2 - 0.25, 0.4, 0), color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', parent=camera.ui, position=(-0.82, 0.45), scale=2,
                  color=color.white, background=True)
hint_text = Text(text='Arrow keys / WASD to steer   |   R to restart', parent=camera.ui,
                  position=(-0.5, -0.46), scale=1.4, color=color.light_gray)
gameover_text = Text(text='', parent=camera.ui, position=(-0.42, 0.05), scale=3.5,
                     color=color.red, background=True, visible=False)

# ---------------- food ----------------
food_entity = Entity(model='cube', scale=0.6, color=color.rgb(255, 70, 70),
                     emissive=color.rgb(140, 0, 0), rotation_x=0.5, rotation_y=0.5)

# ---------------- state ----------------
state = {
    'snake': [],       # list of (x, z) grid cells, head first
    'direction': (1, 0),
    'pending': (1, 0),
    'food': None,
    'score': 0,
    'over': False,
    'timer': 0.0,
    'entities': [],
}

def cell_world(gx, gz):
    return (gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)

def update_score():
    score_text.text = f'Score: {state["score"]}'

def sync_entities():
    # create missing entities
    while len(state['entities']) < len(state['snake']):
        e = Entity(model='cube')
        state['entities'].append(e)
    # destroy extra entities
    while len(state['entities']) > len(state['snake']):
        destroy(state['entities'].pop())
    # position / style every segment (head first)
    for i, (cell, e) in enumerate(zip(state['snake'], state['entities'])):
        e.position = cell_world(*cell)
        if i == 0:
            e.scale = 0.95
            e.color = color.rgb(190, 255, 110)
        else:
            e.scale = 0.82
            e.color = color.rgb(50, 200, 80)

def spawn_food():
    occupied = set(state['snake'])
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        game_over(win=True)
        return
    state['food'] = random.choice(free)
    food_entity.position = cell_world(*state['food'])

def game_over(win=False):
    state['over'] = True
    if win:
        gameover_text.text = 'YOU WIN!\nPress R to restart'
        gameover_text.color = color.rgb(120, 255, 120)
    else:
        gameover_text.text = 'GAME OVER\nPress R to restart'
        gameover_text.color = color.rgb(255, 90, 90)
    gameover_text.visible = True

def new_game():
    for e in state['entities']:
        destroy(e)
    state['entities'] = []
    state['snake'] = [(9, 9), (8, 9), (7, 9)]
    state['direction'] = (1, 0)
    state['pending'] = (1, 0)
    state['score'] = 0
    state['timer'] = 0.0
    state['over'] = False
    gameover_text.visible = False
    sync_entities()
    update_score()
    spawn_food()

def move_snake():
    state['direction'] = state['pending']
    dx, dz = state['direction']
    head = state['snake'][0]
    new_head = (head[0] + dx, head[1] + dz)

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return

    eating = (new_head == state['food'])
    # tail cell is vacated this step, unless we're eating (tail stays)
    body_to_check = state['snake'] if eating else state['snake'][:-1]

    # self collision
    if new_head in body_to_check:
        game_over()
        return

    state['snake'].insert(0, new_head)

    if eating:
        state['score'] += 1
        update_score()
        spawn_food()  # snake grows (no pop)
    else:
        state['snake'].pop()

    sync_entities()

def input(key):
    if key.lower() == 'r':
        new_game()
        return
    if state['over']:
        return

    dirs = {
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    d = dirs.get(key)
    if d is None:
        return

    cur = state['direction']
    pend = state['pending']
    if (d[0], d[1]) == (-cur[0], -cur[1]):
        return
    if (d[0], d[1]) == (-pend[0], -pend[1]):
        return
    if d == pend:
        return
    state['pending'] = d

def update():
    # food animation
    food_entity.rotation_y += time.dt * 2.5
    food_entity.rotation_x += time.dt * 1.5
    food_entity.y = 0.5 + math.sin(time.time * 4) * 0.08

    if state['over']:
        return

    dt = min(time.dt, 0.1)
    state['timer'] += dt
    interval = max(MIN_INTERVAL, BASE_INTERVAL - state['score'] * SPEED_STEP)
    if state['timer'] >= interval:
        state['timer'] = 0
        move_snake()

# ---------------- run ----------------
new_game()
app.run()
