from ursina import *
from math import sin
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

camera.position = (0, 22, 17)
camera.rotation_x = 52

# ---- board ----
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.hex('#2b6e3c'))
for pos, scale in [
    ((0, 0.5, -GRID / 2 - 0.25), (GRID + 1, 1, 0.5)),
    ((0, 0.5, GRID / 2 + 0.25), (GRID + 1, 1, 0.5)),
    ((-GRID / 2 - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
    ((GRID / 2 + 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
]:
    Entity(model='cube', position=pos, scale=scale, color=color.hex('#9c6b3f'))

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
help_text = Text(text='WASD / Arrow keys to steer  |  R to restart',
                 position=(-0.6, -0.45), scale=1, color=color.light_gray)
over_text = Text(text='', position=(0, 0), scale=2.5,
                 color=color.red, origin=(0, 0))
over_text.enabled = False

# ---- game state ----
segments = []
body = []
direction = (1, 0)
pending = (1, 0)
timer = 0.0
step_time = 0.28
score = 0
game_over = False
food = None


def cell_pos(gx, gz):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in body]
    if not free:
        end_game('YOU WIN!  Press R to play again')
        return
    gx, gz = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=color.red, position=cell_pos(gx, gz))
    food.y = 0.6
    food.food_pos = (gx, gz)


def reset():
    global body, direction, pending, score, step_time, timer, game_over, food
    for s in segments:
        destroy(s)
    segments.clear()
    if food:
        destroy(food)
        food = None
    body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending = (1, 0)
    score = 0
    step_time = 0.28
    timer = 0.0
    game_over = False
    for i, (gx, gz) in enumerate(body):
        e = Entity(model='cube', scale=0.92, position=cell_pos(gx, gz),
                   color=color.lime if i == 0 else color.green)
        segments.append(e)
    score_text.text = 'Score: 0'
    over_text.enabled = False
    spawn_food()


def end_game(msg='GAME OVER  -  Press R to restart'):
    global game_over
    game_over = True
    over_text.text = msg
    over_text.enabled = True


def try_turn(dx, dz):
    global pending
    if game_over:
        return
    if (dx, dz) != (-direction[0], -direction[1]):
        pending = (dx, dz)


def step():
    global body, direction, pending, score, step_time, food
    direction = pending
    hx, hz = body[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        return end_game()

    eating = (nx, nz) == food.food_pos
    cells = body if eating else body[:-1]

    # self collision
    if (nx, nz) in cells:
        return end_game()

    body.insert(0, (nx, nz))
    head = Entity(model='cube', scale=0.95, position=cell_pos(nx, nz),
                  color=color.hex('#7CFC00'))
    segments.append(head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.08, step_time * 0.96)
        destroy(food)
        food = None
        spawn_food()
    else:
        destroy(segments.pop())

    for seg, (gx, gz) in zip(segments, body):
        seg.position = cell_pos(gx, gz)


def on_key_down(e):
    key = e.get('key', '')
    if key == 'r':
        if game_over:
            reset()
        return
    if key in ('w', 'up', 'up arrow', 'key_up'):
        try_turn(0, -1)
    elif key in ('s', 'down', 'down arrow', 'key_down'):
        try_turn(0, 1)
    elif key in ('a', 'left', 'left arrow', 'key_left'):
        try_turn(-1, 0)
    elif key in ('d', 'right', 'right arrow', 'key_right'):
        try_turn(1, 0)


window.events.add_handler('key_down', on_key_down)


def update():
    global timer
    if food:
        food.rotation_y += 120 * time.dt
        food.y = 0.6 + sin(time.real_time * 3) * 0.15
    if game_over:
        return
    if held_keys.get('w') or held_keys.get('up arrow'):
        try_turn(0, -1)
    if held_keys.get('s') or held_keys.get('down arrow'):
        try_turn(0, 1)
    if held_keys.get('a') or held_keys.get('left arrow'):
        try_turn(-1, 0)
    if held_keys.get('d') or held_keys.get('right arrow'):
        try_turn(1, 0)

    timer += time.dt
    while timer >= step_time and not game_over:
        timer -= step_time
        step()


reset()
app.run()
