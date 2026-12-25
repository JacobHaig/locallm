from ursina import *
import random
import math

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.05
SPEED_STEP = 0.012

app = Ursina()
scene.color = color.rgb(15, 18, 26)
scene.camera.position = (0, 17, 13)
scene.camera.look_at(0, 0, 0)

DirectionalLight(rotation=(45, 45, 0))

# Board
ground = Entity(model='plane', scale=(GRID, GRID), rotation=(-90, 0, 0),
                color=color.rgb(22, 28, 38), position=(0, -0.05, 0))

line_color = color.rgb(45, 55, 70)
for i in range(GRID + 1):
    p = i - GRID // 2
    Entity(model='cube', scale=(0.06, 0.02, GRID), position=(p, 0.02, 0), color=line_color)
    Entity(model='cube', scale=(GRID, 0.02, 0.06), position=(0, 0.02, p), color=line_color)

wall_color = color.rgb(95, 105, 120)
Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.4), position=(0, 0.3, -GRID / 2 - 0.2), color=wall_color)
Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.4), position=(0, 0.3, GRID / 2 + 0.2), color=wall_color)
Entity(model='cube', scale=(0.4, 0.6, GRID + 0.6), position=(-GRID / 2 - 0.2, 0.3, 0), color=wall_color)
Entity(model='cube', scale=(0.4, 0.6, GRID + 0.6), position=(GRID / 2 + 0.2, 0.3, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.9, 0.42), origin=(0, 0.5),
                 font_size=34, color=color.white)
instructions_text = Text(text='Arrows / WASD steer    R restart', position=(0, -0.45),
                         origin=(0.5, 0.5), font_size=13, color=color.gray)
gameover_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.05),
                    origin=(0.5, 0.5), font_size=34, color=color.red)
gameover_text.visible = False

body = []
snake_ents = []
food_ent = None
food_pos = None
dir = (1, 0)
dir_queue = []
score = 0
interval = START_INTERVAL
timer = 0
state = 'playing'


def cell_world(c, r):
    return (c - GRID / 2 + 0.5, 0.45, r - GRID / 2 + 0.5)


def free_cells():
    occ = set(body)
    return [(c, r) for r in range(GRID) for c in range(GRID) if (c, r) not in occ]


def spawn_food():
    global food_ent, food_pos
    cells = free_cells()
    if not cells:
        return
    c, r = random.choice(cells)
    food_pos = (c, r)
    x, y, z = cell_world(c, r)
    if food_ent is None:
        food_ent = Entity(model='cube', color=color.red, scale=0.55,
                          position=(x, y, z))
    else:
        food_ent.position = (x, y, z)


def reset():
    global body, snake_ents, food_pos, food_ent, dir, dir_queue
    global score, interval, timer, state

    for e in snake_ents:
        destroy(e)
    snake_ents = []
    dir_queue = []
    dir = (1, 0)

    body = [(9, 10), (8, 10), (7, 10)]
    for i, (c, r) in enumerate(body):
        col = color.rgb(70, 215, 90) if i == 0 else color.rgb(45, 165, 65)
        sc = 0.88 if i == 0 else 0.76
        x, y, z = cell_world(c, r)
        e = Entity(model='cube', color=col, scale=sc, position=(x, y, z))
        snake_ents.append(e)

    score = 0
    interval = START_INTERVAL
    timer = 0
    state = 'playing'
    gameover_text.visible = False
    score_text.text = 'Score: 0'
    spawn_food()


def game_over():
    global state
    state = 'over'
    gameover_text.visible = True
    score_text.text = f'Score: {score}'


def step():
    global body, score, interval, state
    global dir, dir_queue

    if dir_queue:
        dir = dir_queue.pop(0)

    dc, dr = dir
    hc, hr = body[0]
    nc, nr = hc + dc, hr + dr

    if nc < 0 or nc >= GRID or nr < 0 or nr >= GRID:
        game_over()
        return

    will_eat = (nc, nr) == food_pos

    if not will_eat:
        # Tail will move away, so only body except the tail blocks us.
        if (nc, nr) in set(body[:-1]):
            game_over()
            return
    elif (nc, nr) in set(body):
        game_over()
        return

    if will_eat:
        new_body = [(nc, nr)] + body
    else:
        new_body = [(nc, nr)] + body[:-1]

    while len(snake_ents) < len(new_body):
        c, r = new_body[len(snake_ents)]
        x, y, z = cell_world(c, r)
        e = Entity(model='cube', color=color.rgb(45, 165, 65), scale=0.76,
                   position=(x, y, z))
        snake_ents.append(e)

    for i, (c, r) in enumerate(new_body):
        e = snake_ents[i]
        x, y, z = cell_world(c, r)
        e.position = (x, y, z)
        if i == 0:
            e.color = color.rgb(70, 215, 90)
            e.scale = 0.88

    if len(snake_ents) > len(new_body):
        tail = snake_ents.pop()
        destroy(tail)

    body = new_body

    if will_eat:
        score += 1
        interval = max(MIN_INTERVAL, START_INTERVAL - SPEED_STEP * score)
        score_text.text = f'Score: {score}'
        spawn_food()


def input(key):
    global dir_queue
    if key == 'r':
        reset()
        return
    if state != 'playing':
        return

    d = None
    if key == 'up' or key == 'w':
        d = (0, -1)
    elif key == 'down' or key == 's':
        d = (0, 1)
    elif key == 'left' or key == 'a':
        d = (-1, 0)
    elif key == 'right' or key == 'd':
        d = (1, 0)
    if d is None:
        return

    base = dir_queue[-1] if dir_queue else dir
    if d == base:
        return
    if d == (-base[0], -base[1]):
        return
    if len(dir_queue) < 2:
        dir_queue.append(d)


def update():
    global timer

    if food_ent is not None:
        s = 0.55 + math.sin(time.time * 5) * 0.07
        food_ent.scale = (s, s, s)

    if state != 'playing':
        return

    timer += time.dt
    if timer >= interval:
        timer = 0
        step()


reset()
app.run()
