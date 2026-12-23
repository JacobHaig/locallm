import random
from ursina import *

GRID = 20


def wx(gx):
    return gx - GRID / 2 + 0.5


def wz(gy):
    return gy - GRID / 2 + 0.5


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 22, 38)
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.crosshair.enabled = False
camera.position = (0, 22, -17)
camera.rotation = (53, 0, 0)

# ground plane
Entity(model='plane', scale=(GRID * 3, GRID * 3, 1),
       color=color.rgb(12, 15, 28), position=(0, -0.7, 0))

# checkerboard tiles
for i in range(GRID):
    for j in range(GRID):
        col = color.rgb(48, 58, 74) if (i + j) % 2 == 0 else color.rgb(36, 46, 60)
        Entity(model='cube', scale=(1, 0.1, 1),
               position=(wx(i), -0.55, wz(j)), color=col)

# walls
wall_color = color.rgb(90, 140, 220, 0.35)
edge = GRID / 2 + 0.25
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.1, -edge), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.1, edge), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-edge, 0.1, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(edge, 0.1, 0), color=wall_color)

# UI
score_text = Text(text='', position=(-0.86, 0.42), scale=1.5,
                  color=color.gold, parent=camera)
over_text = Text(text='GAME OVER  -  press R to restart', origin=(0, 0),
                 position=(0, 0), scale=1.6, color=color.red, parent=camera)
over_text.enabled = False

# food
food = Entity(model='cube', scale=0.7, color=color.rgb(235, 90, 60))

# state
body = []
segments = []
direction = (0, 1)
pending = (0, 1)
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0.0


def make_seg(gx, gy, head):
    e = Entity(model='cube', scale=0.9, position=(wx(gx), 0, wz(gy)))
    e.color = color.lime if head else color.green
    return e


def recolor():
    for i, e in enumerate(segments):
        e.color = color.lime if i == 0 else color.green


def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in body]
    if not free:
        return
    food_pos = random.choice(free)
    food.position = (wx(food_pos[0]), 0.5, wz(food_pos[1]))


def reset():
    global body, segments, direction, pending, score, game_over, move_timer
    for e in segments:
        destroy(e)
    segments = []
    body = [(10, 9), (10, 8), (10, 7)]
    for i, (x, y) in enumerate(body):
        segments.append(make_seg(x, y, head=(i == 0)))
    direction = (0, 1)
    pending = (0, 1)
    score = 0
    game_over = False
    move_timer = 0.0
    over_text.enabled = False
    spawn_food()


def step():
    global direction, pending, game_over
    # block reversing into the neck
    if pending != (-direction[0], -direction[1]):
        direction = pending
    dx, dy = direction
    hx, hy = body[0]
    nx, ny = hx + dx, hy + dy
    # wall or self collision
    if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in body:
        game_over = True
        over_text.enabled = True
        return
    body.insert(0, (nx, ny))
    if (nx, ny) == food_pos:
        score += 1
        segments.insert(0, make_seg(nx, ny, head=True))
        segments.append(make_seg(body[-1][0], body[-1][1], head=False))
        recolor()
        spawn_food()
    else:
        body.pop()
        destroy(segments.pop())
    recolor()
    for e, (x, y) in zip(segments, body):
        e.position = (wx(x), 0, wz(y))


def update():
    global pending, move_timer
    score_text.text = f'Score: {score}'
    food.rotation_y += time.dt * 90
    food.y = 0.5 + sin(time.time() * 4) * 0.15

    if game_over:
        if held_keys['r']:
            reset()
        return

    if held_keys['r']:
        reset()
        return

    if held_keys['w'] or held_keys['arrow up']:
        pending = (0, 1)
    elif held_keys['s'] or held_keys['arrow down']:
        pending = (0, -1)
    elif held_keys['a'] or held_keys['arrow left']:
        pending = (-1, 0)
    elif held_keys['d'] or held_keys['arrow right']:
        pending = (1, 0)

    move_timer += time.dt
    interval = max(0.07, 0.2 - 0.005 * score)
    if move_timer >= interval:
        move_timer = 0.0
        step()


reset()
app.run()
