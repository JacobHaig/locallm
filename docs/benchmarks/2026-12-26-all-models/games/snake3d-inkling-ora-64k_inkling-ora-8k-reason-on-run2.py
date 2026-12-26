from ursina import *
from random import choice, randint

N = 20
HALF = N / 2.0

window.title = "3D Snake"
window.size = (1100, 850)
window.fps_max = 60

Sky(color=color.rgba(0.06, 0.09, 0.13, 1))
camera.position = (0, 24, 13)
camera.rotation_x = -55

# ---- Board ----
ground = Entity('cube', scale=(N, 0.3, N), position=(0, -0.16, 0),
                color=color.rgba(0.13, 0.16, 0.20, 1))
for i in range(N + 1):
    p = i - HALF
    Entity('cube', scale=(N, 0.05, 0.07), position=(0, 0.03, p),
           color=color.rgba(0.35, 0.42, 0.52, 0.55))
    Entity('cube', scale=(0.07, 0.05, N), position=(p, 0.03, 0),
           color=color.rgba(0.35, 0.42, 0.52, 0.55))

wall_h = 1.2
wall_color = color.rgba(0.30, 0.35, 0.45, 1)
Entity('cube', scale=(N + 0.6, wall_h, 0.6), position=(0, wall_h / 2, -(HALF + 0.3)), color=wall_color)
Entity('cube', scale=(N + 0.6, wall_h, 0.6), position=(0, wall_h / 2,  (HALF + 0.3)), color=wall_color)
Entity('cube', scale=(0.6, wall_h, N + 0.6), position=(-(HALF + 0.3), wall_h / 2, 0), color=wall_color)
Entity('cube', scale=(0.6, wall_h, N + 0.6), position=( (HALF + 0.3), wall_h / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', screen=True, position=(0, 0.92), scale=1.8,
                  color=color.white, background=False)

# ---- State ----
snake = []
dir_ = (1, 0)
next_dir = (1, 0)
food = None
food_entity = None
score = 0
interval = 0.22
step_timer = 0.0
game_over = False
snake_entities = []
msg_text = None


def cell_world(x, z):
    return (x - HALF + 0.5, 0.5, z - HALF + 0.5)


def spawn_food():
    global food, food_entity
    occupied = set(snake)
    free = [(x, z) for x in range(N) for z in range(N) if (x, z) not in occupied]
    if not free:
        game_over_msg()
        return
    food = choice(free)
    if food_entity is None:
        food_entity = Entity('cube', scale=0.75, color=color.red,
                             position=cell_world(*food))
    else:
        food_entity.position = cell_world(*food)


def sync_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity('cube', scale=0.82, color=color.lime,
                                     position=cell_world(0, 0)))
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for i, (x, z) in enumerate(snake):
        e = snake_entities[i]
        e.position = cell_world(x, z)
        e.color = color.lime if i == 0 else color.rgba(0.05, 0.45, 0.16, 1)


def game_over_msg():
    global game_over, msg_text
    game_over = True
    if msg_text is None:
        msg_text = Text(text='GAME OVER  -  Press R to restart', screen=True,
                        position=(0, 0.1), scale=3, color=color.red,
                        background=False)


def reset():
    global snake, dir_, next_dir, food, food_entity, score, interval
    global step_timer, game_over, snake_entities, msg_text
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    if msg_text is not None:
        msg_text.destroy()
        msg_text = None
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    dir_ = (1, 0)
    next_dir = (1, 0)
    score = 0
    interval = 0.22
    step_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    spawn_food()
    sync_entities()


def step():
    global snake, dir_, score, interval
    dir_ = next_dir
    head_x, head_z = snake[0]
    nx = head_x + dir_[0]
    nz = head_z + dir_[1]
    if nx < 0 or nx >= N or nz < 0 or nz >= N:
        game_over_msg()
        return
    if (nx, nz) in snake:
        game_over_msg()
        return
    snake.insert(0, (nx, nz))
    if (nx, nz) == food:
        score += 1
        interval = max(0.05, 0.22 * (0.965 ** score))
        score_text.text = f'Score: {score}'
        spawn_food()  # no tail removal -> growth
    else:
        snake.pop()
    sync_entities()


def input(key):
    name = key.name
    if name == 'r':
        if game_over:
            reset()
        return
    if game_over:
        return
    nd = None
    if name in ('left', 'a'):
        nd = (-1, 0)
    elif name in ('right', 'd'):
        nd = (1, 0)
    elif name in ('up', 'w'):
        nd = (0, -1)
    elif name in ('down', 's'):
        nd = (0, 1)
    if nd is None:
        return
    if nd == (-next_dir[0], -next_dir[1]):
        return
    next_dir = nd


def update():
    if not game_over:
        step_timer += time.dt
        if step_timer >= interval:
            step_timer = 0.0
            step()
    if food_entity is not None:
        food_entity.y = 0.55 + sin(time.time * 6) * 0.18
        food_entity.rotation_y += time.dt * 2


reset()

app.run()
