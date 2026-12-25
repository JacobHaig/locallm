from ursina import Ursina, Entity, Text, color, time
from math import sin
import random

app = Ursina()

GRID = 20
HALF = GRID // 2  # cells range -9..9

# ---------- camera ----------
camera.position = (0, 21, -14)
camera.look_at(0, 0, 0)

# ---------- board ----------
board = Entity(model='plane', scale=(GRID + 0.6, 1, GRID + 0.6),
               color=color.rgb(16, 24, 36), position=(0, -0.06, 0))

for i in range(-HALF + 1, HALF):
    Entity(model='cube', scale=(GRID, 0.02, 0.03),
           color=color.rgb(35, 48, 68), position=(0, 0, i))
    Entity(model='cube', scale=(0.03, 0.02, GRID),
           color=color.rgb(35, 48, 68), position=(i, 0, 0))

wall_color = color.rgb(90, 130, 180)
wall_h = 0.8
Entity(model='cube', scale=(GRID + 0.8, wall_h, 0.4), color=wall_color,
       position=(0, wall_h / 2 - 0.1, HALF + 0.2))
Entity(model='cube', scale=(GRID + 0.8, wall_h, 0.4), color=wall_color,
       position=(0, wall_h / 2 - 0.1, -HALF - 0.2))
Entity(model='cube', scale=(0.4, wall_h, GRID + 0.8), color=wall_color,
       position=(HALF + 0.2, wall_h / 2 - 0.1, 0))
Entity(model='cube', scale=(0.4, wall_h, GRID + 0.8), color=wall_color,
       position=(-HALF - 0.2, wall_h / 2 - 0.1, 0))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, anchor_x='left', anchor_y='top')

instructions_text = Text(text='WASD / Arrow Keys to steer   |   R to restart',
                         position=(0, -0.42), scale=1.2,
                         color=color.rgb(170, 190, 215), anchor_y='bottom')

game_over_text = Text(text='GAME OVER\nPress R to restart',
                      position=(0, 0.15), scale=4,
                      color=color.rgb(255, 90, 90), visible=False)

# ---------- food ----------
food = Entity(model='cube', color=color.rgb(255, 70, 70),
              scale=0.6, position=(0, 0.35, 0))

# ---------- game state ----------
snake = []                     # list of (x, z), head first
segment_entities = []
direction = (0, 1)             # (dx, dz)
dir_queue = []
score = 0
elapsed = 0.0
step_time = 0.16
game_over = False
food_pos = (0, 0)


def spawn_food():
    global food_pos
    occupied = set(snake)
    empty = [(x, z) for x in range(-HALF + 1, HALF)
                    for z in range(-HALF + 1, HALF)
             if (x, z) not in occupied]
    food_pos = random.choice(empty)
    food.position = (food_pos[0], 0.35, food_pos[1])


def sync_entities():
    while len(segment_entities) < len(snake):
        e = Entity(model='cube', scale=(0.85, 0.5, 0.85))
        segment_entities.append(e)
    while len(segment_entities) > len(snake):
        segment_entities.pop().destroy()
    for i, (x, z) in enumerate(snake):
        e = segment_entities[i]
        e.position = (x, 0.3, z)
        if i == 0:
            e.color = color.rgb(190, 255, 110)
            e.scale = (0.95, 0.6, 0.95)
        else:
            t = i / max(1, len(snake))
            e.color = color.lerp(color.rgb(60, 205, 80),
                                 color.rgb(18, 115, 42), t)
            e.scale = (0.85, 0.5, 0.85)


def game_over_now():
    global game_over
    game_over = True
    game_over_text.visible = True


def move_snake():
    global direction, score, step_time, game_over
    if dir_queue:
        new_dir = dir_queue.pop(0)
        if not (new_dir[0] == -direction[0] and new_dir[1] == -direction[1]):
            direction = new_dir

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if abs(new_head[0]) >= HALF or abs(new_head[1]) >= HALF:
        game_over_now()
        return
    if new_head in set(snake):
        game_over_now()
        return

    snake.insert(0, new_head)

    if new_head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.05, 0.16 - score * 0.008)  # gradual speed-up
        spawn_food()
    else:
        snake.pop()

    sync_entities()


def queue_direction(d):
    last = dir_queue[-1] if dir_queue else direction
    if d == last:
        return
    if d[0] == -last[0] and d[1] == -last[1]:
        return
    if len(dir_queue) < 3:
        dir_queue.append(d)


def restart():
    global snake, direction, dir_queue, score, elapsed, step_time, game_over
    for e in segment_entities:
        e.destroy()
    segment_entities.clear()
    snake = [(0, 0), (0, -1), (0, -2)]
    direction = (0, 1)
    dir_queue = []
    score = 0
    elapsed = 0.0
    step_time = 0.16
    game_over = False
    game_over_text.visible = False
    score_text.text = 'Score: 0'
    spawn_food()
    sync_entities()


def input(key):
    k = key.lower()
    if k == 'r':
        restart()
        return
    if game_over:
        return
    if k in ('arrow up', 'w'):
        queue_direction((0, 1))
    elif k in ('arrow down', 's'):
        queue_direction((0, -1))
    elif k in ('arrow left', 'a'):
        queue_direction((-1, 0))
    elif k in ('arrow right', 'd'):
        queue_direction((1, 0))


def update():
    # pulsing food
    s = 0.6 + 0.15 * sin(time.time * 6)
    food.scale = (s, s, s)

    if game_over:
        return

    elapsed += time.dt
    while elapsed >= step_time:
        elapsed -= step_time
        move_snake()
        if game_over:
            break


restart()

app.run()
