from ursina import *
import random

GRID = 20

def cell_to_world(col, row):
    return Vec3(col - (GRID - 1) / 2, 0.4, row - (GRID - 1) / 2)

app = Ursina()
window.title = '3D Snake'
scene.background_color = color.rgb(12, 12, 22)

camera.position = (0, 24, -19)
camera.look_at(Vec3(0, 0, 0))

DirectionalLight(rotation=(50, -30, 0), shadows=False)

# floor
Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       color=color.rgb(40, 90, 40), double_sided=True)

# grid lines
for i in range(GRID + 1):
    Entity(model='cube', scale=(0.04, 0.02, GRID),
           position=(i - GRID / 2, 0.02, 0),
           color=color.rgba(255, 255, 255, 50), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.04),
           position=(0, 0.02, i - GRID / 2),
           color=color.rgba(255, 255, 255, 50), unlit=True)

# walls
wall_color = color.rgb(120, 80, 50)
Entity(model='cube', scale=(GRID + 0.6, 1, 0.3), position=(0, 0.5, GRID / 2 + 0.15), color=wall_color)
Entity(model='cube', scale=(GRID + 0.6, 1, 0.3), position=(0, 0.5, -GRID / 2 - 0.15), color=wall_color)
Entity(model='cube', scale=(0.3, 1, GRID + 0.6), position=(GRID / 2 + 0.15, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.3, 1, GRID + 0.6), position=(-GRID / 2 - 0.15, 0.5, 0), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.8, color=color.gold, parent=scene.ui)
hint_text = Text(text='WASD / Arrow keys to steer  |  R to restart',
                 position=(0, -0.46), origin=(0.5, 0.5), scale=1.1,
                 color=color.rgba(255, 255, 255, 180), parent=scene.ui)
game_over_text = Text(text='', position=(0, 0.05), origin=(0.5, 0.5), scale=2.2,
                      color=color.red, parent=scene.ui)

# food
food = Entity(model='cube', scale=0.7, texture='white_cube', color=color.red)

game = {'alive': False}

def new_segment(col, row, head=False):
    return Entity(model='cube', scale=0.9, texture='white_cube',
                  position=cell_to_world(col, row),
                  color=color.lime if head else color.rgb(60, 190, 80))

def spawn_food():
    occupied = set(game['cells'])
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    if not free:
        game_over('You win!')
        return
    cell = random.choice(free)
    game['food_cell'] = cell
    food.position = cell_to_world(*cell)

def game_over(msg):
    game['alive'] = False
    game_over_text.text = msg + '  -  Press R to restart'

def reset_game():
    for e in game.get('entities', []):
        destroy(e)
    start = [(10, 10), (9, 10), (8, 10)]
    entities = [new_segment(c, r, head=(i == 0)) for i, (c, r) in enumerate(start)]
    game.update(cells=start, entities=entities, direction=(1, 0),
                pending=(1, 0), score=0, timer=0, alive=True)
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    spawn_food()

def step_interval():
    return max(0.07, 0.22 - game['score'] * 0.006)

def step():
    dc, dr = game['pending']
    game['direction'] = (dc, dr)
    hc, hr = game['cells'][0]
    nc, nr = hc + dc, hr + dr
    if not (0 <= nc < GRID and 0 <= nr < GRID) or (nc, nr) in game['cells']:
        game_over('Game over!')
        return
    ate = (nc, nr) == game['food_cell']
    game['cells'].insert(0, (nc, nr))
    game['entities'].insert(0, new_segment(nc, nr, head=True))
    if len(game['entities']) > 1:
        game['entities'][1].color = color.rgb(60, 190, 80)
    if ate:
        game['score'] += 1
        score_text.text = 'Score: %d' % game['score']
        spawn_food()
    else:
        game['cells'].pop()
        destroy(game['entities'].pop())

key_dirs = {
    'w': (0, 1), 'up arrow': (0, 1),
    's': (0, -1), 'down arrow': (0, -1),
    'a': (-1, 0), 'left arrow': (-1, 0),
    'd': (1, 0), 'right arrow': (1, 0),
}

def input(key):
    if key == 'r':
        reset_game()
        return
    if game['alive'] and key in key_dirs:
        dc, dr = key_dirs[key]
        cdc, cdr = game['direction']
        if (dc, dr) != (-cdc, -cdr):
            game['pending'] = (dc, dr)

def update():
    if not game['alive']:
        return
    food.rotation_y += 90 * time.dt
    food.rotation_x += 45 * time.dt
    game['timer'] += time.dt
    while game['alive'] and game['timer'] >= step_interval():
        game['timer'] -= step_interval()
        step()

reset_game()
app.run()
