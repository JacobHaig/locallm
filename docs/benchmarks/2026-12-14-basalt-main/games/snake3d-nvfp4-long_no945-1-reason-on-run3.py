from ursina import *
import random

GRID = 20
CENTER = (GRID - 1) / 2
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07
SPEEDUP = 0.006

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle
camera.position = (CENTER, 24, -12)
camera.rotation_x = 58

# Board: base floor + checkerboard cells
floor = Entity(model='plane', scale=(GRID, 1, GRID),
               position=(CENTER, -0.01, CENTER), color=color.rgb(35, 80, 35))
for x in range(GRID):
    for z in range(GRID):
        s = 0 if (x + z) % 2 == 0 else 14
        Entity(model='plane', scale=(1, 1, 1), position=(x, 0, z),
               color=color.rgb(52 + s, 110 + s, 52 + s))

# Walls around the board
wc = color.rgb(110, 75, 45)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(CENTER, 0.6, -1.5), color=wc)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(CENTER, 0.6, GRID + 0.5), color=wc)
Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(-1.5, 0.6, CENTER), color=wc)
Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(GRID + 0.5, 0.6, CENTER), color=wc)

# UI
food = Entity(model='cube', scale=0.7, color=color.red, y=0.5)
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white)
gameover_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                     scale=2.2, color=color.red, background=True, visible=False)

state = {}
segments = []

DIRS = [
    (('w', 'up arrow', 'arrow up'), (0, 1)),
    (('s', 'down arrow', 'arrow down'), (0, -1)),
    (('a', 'left arrow', 'arrow left'), (-1, 0)),
    (('d', 'right arrow', 'arrow right'), (1, 0)),
]


def key_down(k):
    return bool(held_keys.get(k, False)) if isinstance(held_keys, dict) else False


def make_segment(pos, head=False):
    return Entity(model='cube', scale=0.95,
                  color=color.lime if head else color.green,
                  position=(pos[0], 0.5, pos[1]))


def spawn_food():
    occupied = set(state['cells'])
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        game_over()
        return
    state['food'] = random.choice(free)
    food.position = (state['food'][0], 0.5, state['food'][1])


def reset_game():
    global segments
    for e in segments:
        destroy(e)
    segments = []
    cells = [(9, 9), (9, 10), (9, 11)]  # head first, moving toward +z
    state['cells'] = cells
    state['dir'] = (0, 1)
    state['timer'] = 0.0
    state['interval'] = START_INTERVAL
    state['score'] = 0
    state['game_over'] = False
    for i, c in enumerate(cells):
        segments.append(make_segment(c, head=(i == 0)))
    spawn_food()
    score_text.text = 'Score: 0'
    gameover_text.visible = False


def game_over():
    state['game_over'] = True
    gameover_text.visible = True


def step():
    hx, hz = state['cells'][0]
    dx, dz = state['dir']
    nx, nz = hx + dx, hz + dz

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return

    eats = (nx, nz) == state['food']
    body = state['cells']
    check = body if eats else body[:-1]  # tail cell frees up unless growing
    if (nx, nz) in check:
        game_over()
        return

    body.insert(0, (nx, nz))
    if eats:
        state['score'] += 1
        score_text.text = 'Score: %d' % state['score']
        state['interval'] = max(MIN_INTERVAL, state['interval'] - SPEEDUP)
        segments.append(make_segment((nx, nz)))
        spawn_food()
    else:
        body.pop()
        destroy(segments.pop())

    for i, e in enumerate(segments):
        e.position = (body[i][0], 0.5, body[i][1])


def update():
    if key_down('r'):
        reset_game()

    food.rotation_y += time.dt * 120

    if state.get('game_over', True):
        return

    for aliases, d in DIRS:
        if any(key_down(k) for k in aliases):
            # ignore direct reversal
            if d[0] != -state['dir'][0] or d[1] != -state['dir'][1]:
                state['dir'] = d
            break

    state['timer'] += time.dt
    if state['timer'] >= state['interval']:
        state['timer'] = 0.0
        step()


reset_game()
app.run()
