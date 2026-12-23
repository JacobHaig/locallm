from ursina import *
import random
import math

GRID = 20
HALF = (GRID - 1) / 2

UP    = (0, 1)
DOWN  = (0, -1)
LEFT  = (-1, 0)
RIGHT = (1, 0)

HEAD_COLOR = color.lime
BODY_COLOR = color.rgb(30, 140, 60)
FOOD_COLOR = color.rgb(230, 60, 60)
WALL_COLOR = color.rgb(90, 90, 110)
LINE_COLOR = color.rgb(60, 60, 75)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)

# --- camera looking down at an angle ---
camera.position = (0, 20, -18)
camera.rotation = (45, 0, 0)

# --- board ---
Entity(model='plane', scale=(GRID, GRID, GRID), texture_scale=(GRID, GRID),
       position=(0, -0.52, 0), color=color.dark_gray)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, -0.48, 0), color=LINE_COLOR)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, -0.48, p), color=LINE_COLOR)

Entity(model='cube', scale=(GRID + 1, 1, 0.6), position=(0, 0, -10.4), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 1, 1, 0.6), position=(0, 0, 10.4),  color=WALL_COLOR)
Entity(model='cube', scale=(0.6, 1, GRID + 1), position=(-10.4, 0, 0), color=WALL_COLOR)
Entity(model='cube', scale=(0.6, 1, GRID + 1), position=(10.4, 0, 0),  color=WALL_COLOR)

# --- entities / UI ---
food = Entity(model='cube', scale=0.8, color=FOOD_COLOR)

score_text = Text(text='', position=(-0.87, 0.45), scale=1.4, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      position=(0, 0.05), scale=2, color=color.rgb(255, 80, 80))
game_over_text.enabled = False

# --- game state ---
snake = []
segments = []
direction = RIGHT
pending_dir = RIGHT
score = 0
game_over_flag = False
step_timer = 0.0
food_pos = (0, 0)


def wpos(gx, gy):
    return (gx - HALF, 0.0, gy - HALF)


def make_segment(gx, gy, head=False):
    return Entity(model='cube', position=wpos(gx, gy), scale=0.9,
                  color=HEAD_COLOR if head else BODY_COLOR)


def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    food_pos = random.choice(free)
    food.position = wpos(*food_pos)


def update_score():
    score_text.text = f'Score: {score}'


def step_interval():
    return max(0.07, 0.25 - score * 0.006)


def end_game():
    global game_over_flag
    game_over_flag = True
    game_over_text.enabled = True


def reset():
    global snake, segments, direction, pending_dir, score
    global game_over_flag, step_timer
    for e in segments:
        destroy(e)
    snake = [(9, 9), (8, 9), (7, 9)]
    segments = [make_segment(gx, gy, head=(i == 0)) for i, (gx, gy) in enumerate(snake)]
    direction = RIGHT
    pending_dir = RIGHT
    score = 0
    game_over_flag = False
    step_timer = 0.0
    game_over_text.enabled = False
    spawn_food()
    update_score()


def do_step():
    global direction, pending_dir, score, step_timer

    if pending_dir != (-direction[0], -direction[1]):
        direction = pending_dir

    gx, gy = snake[0]
    new = (gx + direction[0], gy + direction[1])

    eating = (new == food_pos)
    body = snake if eating else snake[:-1]

    if new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID or new in body:
        end_game()
        return

    if not eating:
        destroy(segments.pop())

    snake.insert(0, new)
    segments.insert(0, make_segment(*new, head=True))
    if len(segments) > 1:
        segments[1].color = BODY_COLOR

    if eating:
        score += 1
        update_score()
        spawn_food()


def update():
    global step_timer

    if held_keys['r']:
        reset()
        return

    if game_over_flag:
        return

    if held_keys['up arrow'] or held_keys['w']:
        pending_dir = UP
    elif held_keys['down arrow'] or held_keys['s']:
        pending_dir = DOWN
    elif held_keys['left arrow'] or held_keys['a']:
        pending_dir = LEFT
    elif held_keys['right arrow'] or held_keys['d']:
        pending_dir = RIGHT

    step_timer += time.dt
    if step_timer >= step_interval():
        step_timer = 0.0
        do_step()

    # food animation
    food.y = 0.5 + math.sin(time.time() * 4) * 0.15
    food.rotation_y += time.dt * 90


reset()
app.run()
