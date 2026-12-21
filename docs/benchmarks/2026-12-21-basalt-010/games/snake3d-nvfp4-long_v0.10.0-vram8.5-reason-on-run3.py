from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
if Editor_camera and hasattr(Editor_camera, 'camera'):
    Editor_camera.camera = None

scene.background.color = color.rgb(20, 20, 35)

camera.position = (0, 20, -18)
camera.rotation_x = 52

# ---- Board ----
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(46, 96, 46),
       position=(0, 0, 0), double_sided=True)

wall_mat = color.rgb(90, 90, 110)
Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(-(GRID / 2 + 0.5), 0.6, 0), color=wall_mat)
Entity(model='cube', scale=(1, 1.2, GRID + 2), position=((GRID / 2 + 0.5), 0.6, 0), color=wall_mat)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.6, -(GRID / 2 + 0.5)), color=wall_mat)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.6, (GRID / 2 + 0.5)), color=wall_mat)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.gold, font='vcr')
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(0, -0.45), origin=(0, 0), scale=1.1, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      scale=2.4, color=color.red, enabled=False, font='vcr')

# ---- Game state ----
def world(cell):
    return Vec3(cell[0] - OFF, 0.5, cell[1] - OFF)

segments = []
cells = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
food_entity = None
score = 0
game_over = False
step_timer = 0.0
step_delay = 0.25

def make_segment(cell, head=False):
    return Entity(model='cube', scale=0.9, color=color.lime
                  if head else color.rgb(30, 160, 60), position=world(cell))

def spawn_food():
    global food_pos, food_entity
    empty = [ (x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells ]
    if not empty:
        return
    food_pos = random.choice(empty)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.75, color=color.red, position=world(food_pos))

def reset_game():
    global segments, cells, direction, pending_direction, score
    global game_over, step_timer, step_delay, food_entity, food_pos
    for e in segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    segments, cells = [], []
    start = [(10, 10), (9, 10), (8, 10)]
    for i, c in enumerate(start):
        cells.append(c)
        segments.append(make_segment(c, head=(i == 0)))
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    step_timer = 0.0
    step_delay = 0.25
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    spawn_food()

def game_over_state():
    global game_over
    game_over = True
    game_over_text.enabled = True

def step():
    global direction, pending_direction, score, step_delay, segments, cells

    direction = pending_direction
    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    ate = (nx, nz) == food_pos
    body_to_check = cells if ate else cells[:-1]

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body_to_check:
        game_over_state()
        return

    cells.insert(0, (nx, nz))
    if ate:
        segments.append(make_segment(cells[-1]))
        score += 1
        score_text.text = 'Score: %d' % score
        step_delay = max(0.07, 0.25 - score * 0.008)
        spawn_food()
    else:
        cells.pop()

    for i, e in enumerate(segments):
        e.position = world(cells[i])

def update():
    global direction, pending_direction, step_timer

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + abs(sin(time.time * 4)) * 0.2

    if game_over:
        if held_keys['r']:
            reset_game()
        return

    dx, dz = direction
    if held_keys['up arrow'] or held_keys['w']:
        pending_direction = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        pending_direction = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        pending_direction = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        pending_direction = (1, 0)

    if (pending_direction[0] == -dx and pending_direction[1] == -dz):
        pending_direction = direction

    if held_keys['r']:
        reset_game()
        return

    step_timer += time.dt
    if step_timer >= step_delay:
        step_timer = 0.0
        step()

reset_game()
app.run()
