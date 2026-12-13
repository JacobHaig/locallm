from ursina import *
import random

GRID = 20
CELL = 1.0

def cell_to_world(i, j):
    return Vec3((i - (GRID - 1) / 2) * CELL, 0.5, (j - (GRID - 1) / 2) * CELL)

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Scene ----------
Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL), color=color.from_hex('#2d5a2d'),
       position=(0, -0.01, 0))
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='plane', scale=(CELL, 1, CELL), color=color.from_hex('#356b35'),
                   position=(cell_to_world(i, j).x, 0, cell_to_world(i, j).z))

# Walls
wall_h, wall_t = 1.0, 0.5
half = GRID * CELL / 2 + wall_t / 2
for pos, scale in [((0, wall_h / 2, half), (GRID * CELL + 2 * wall_t, wall_h, wall_t)),
                   ((0, wall_h / 2, -half), (GRID * CELL + 2 * wall_t, wall_h, wall_t)),
                   ((half, wall_h / 2, 0), (wall_t, wall_h, GRID * CELL)),
                   ((-half, wall_h / 2, 0), (wall_t, wall_h, GRID * CELL))]:
    Entity(model='cube', position=pos, scale=scale, color=color.from_hex('#8b5a2b'))

# Camera
editor_camera = EditorCamera(enabled=False)
camera.position = (0, 22, -20)
camera.rotation_x = 50

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3, color=color.yellow)

# ---------- Game state ----------
snake_body_mat = color.from_hex('#4caf50')
head_mat = color.from_hex('#81c784')

game = {}

def reset_game():
    game['cells'] = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    game['dir'] = Vec2(1, 0)
    game['pending_dir'] = Vec2(1, 0)
    game['score'] = 0
    game['game_over'] = False
    game['acc'] = 0.0
    for e in game.get('body', []):
        destroy(e)
    game['body'] = []
    for idx, (i, j) in enumerate(game['cells']):
        e = Entity(model='cube', scale=(CELL * 0.95, CELL * 0.95, CELL * 0.95),
                   position=cell_to_world(i, j),
                   color=head_mat if idx == 0 else snake_body_mat)
        game['body'].append(e)
    score_text.text = 'Score: 0'
    msg_text.text = 'Use arrows / WASD to steer'
    spawn_food()

def spawn_food():
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in game['cells']]
    if not free:
        game_over(True)
        return
    cell = random.choice(free)
    if 'food' in game:
        destroy(game['food'])
    game['food'] = Entity(model='cube', scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
                          position=cell_to_world(*cell), color=color.red)
    game['food_cell'] = cell

def game_over(won=False):
    game['game_over'] = True
    msg_text.text = 'You WIN!' if won else 'GAME OVER — press R to restart'
    if 'food' in game:
        destroy(game['food'])

def step():
    game['dir'] = game['pending_dir']
    d = game['dir']
    head = game['cells'][0]
    new = (head[0] + int(d.x), head[1] + int(d.y))

    # Wall collision
    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
        game_over()
        return

    eating = (new == game['food_cell'])
    body_to_check = game['cells'] if eating else game['cells'][:-1]
    if new in body_to_check:
        game_over()
        return

    game['cells'].insert(0, new)
    if eating:
        game['score'] += 1
        score_text.text = f'Score: {game["score"]}'
        grow = Entity(model='cube', scale=(CELL * 0.95, CELL * 0.95, CELL * 0.95),
                      position=cell_to_world(*game['cells'][-1]), color=snake_body_mat)
        game['body'].append(grow)
        spawn_food()
    else:
        old = game['body'].pop()
        destroy(old)

    # Update visuals
    for idx, (i, j) in enumerate(game['cells']):
        game['body'][idx].position = cell_to_world(i, j)
        game['body'][idx].color = head_mat if idx == 0 else snake_body_mat

def current_interval():
    return max(0.07, 0.25 - game['score'] * 0.006)

def input(key):
    if game.get('game_over', False):
        if key == 'r':
            reset_game()
        return
    d = game['dir']
    nd = None
    if key in ('up arrow', 'w'):
        nd = Vec2(0, 1)
    elif key in ('down arrow', 's'):
        nd = Vec2(0, -1)
    elif key in ('left arrow', 'a'):
        nd = Vec2(-1, 0)
    elif key in ('right arrow', 'd'):
        nd = Vec2(1, 0)
    if nd is not None and nd != -d:
        game['pending_dir'] = nd

def update():
    if not game or game.get('game_over', False):
        return
    game['acc'] += time.dt
    interval = current_interval()
    while game['acc'] >= interval and not game['game_over']:
        game['acc'] -= interval
        step()

reset_game()
app.run()
