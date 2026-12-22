from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2

app = App(title='3D Snake')
window.exit_button.visible = False

camera.position = (0, 24, -24)
camera.rotation_x = 45
camera.fov = 60

# ---------- board ----------
Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.green.darken(0.85))
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='cube', scale=(1, 0.22, 1),
                   position=(i - OFF, 0, j - OFF), color=color.green.darken(0.55))

# walls
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.4, -(OFF + 1)), color=color.dark_gray)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.4,  (OFF + 1)), color=color.dark_gray)
Entity(model='cube', scale=(1, 1.2, GRID),     position=(-(OFF + 1), 0.4, 0), color=color.dark_gray)
Entity(model='cube', scale=(1, 1.2, GRID),     position=( (OFF + 1), 0.4, 0), color=color.dark_gray)

# ---------- UI ----------
score_text = Text('Score: 0', position=(-0.87, 0.44), scale=1.5, color=color.white)
hint_text  = Text('Arrows / WASD to steer   -   R to restart',
                  position=(-0.87, -0.45), scale=1.1, color=color.light_gray)
over_text  = Text('', position=(0, 0.02), scale=2.4, color=color.red)

# ---------- game state ----------
snake = []        # grid coords (i, j), head first
segments = []     # matching cube entities
food = None
food_pos = None
direction = (0, 1)
pending = (0, 1)
timer = 0.0
alive = True
score = 0


def make_segment(i, j, is_head):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                  position=(i - OFF, 0.5, j - OFF),
                  color=color.lime if is_head else color.green)


def spawn_food():
    global food, food_pos
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in snake]
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red)
    food.position = (food_pos[0] - OFF, 0.5, food_pos[1] - OFF)


def reset():
    global snake, segments, food_pos, direction, pending, timer, alive, score
    for s in segments:
        destroy(s)
    if food:
        destroy(food)
        food = None
    snake = [(10, 5), (10, 4), (10, 3)]
    segments = [make_segment(*c, is_head=(k == 0)) for k, c in enumerate(snake)]
    direction = (0, 1)
    pending = (0, 1)
    timer = 0.22
    alive = True
    score = 0
    score_text.text = 'Score: 0'
    over_text.text = ''
    spawn_food()


def move_interval():
    return max(0.07, 0.22 - 0.005 * score)


def game_over():
    global alive
    alive = False
    over_text.text = 'GAME OVER\nPress R to restart'


def step():
    global direction, pending, alive, score
    if pending != (-direction[0], -direction[1]):
        direction = pending

    hi, hj = snake[0]
    ni, nj = hi + direction[0], hj + direction[1]

    if not (0 <= ni < GRID and 0 <= nj < GRID):
        game_over()
        return

    grows = ((ni, nj) == food_pos)
    body = snake if grows else snake[:-1]
    if (ni, nj) in body:
        game_over()
        return

    snake.insert(0, (ni, nj))
    segments.insert(0, make_segment(ni, nj, True))

    if grows:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        destroy(segments.pop())

    for s in segments[1:]:
        s.color = color.green
    segments[0].color = color.lime.darken(0.2)


def update():
    global pending, timer, alive
    keys = input()

    if alive:
        if 'w' in keys or 'up arrow' in keys:
            pending = (0, 1)
        elif 's' in keys or 'down arrow' in keys:
            pending = (0, -1)
        elif 'a' in keys or 'left arrow' in keys:
            pending = (-1, 0)
        elif 'd' in keys or 'right arrow' in keys:
            pending = (1, 0)

        timer -= time.dt
        if timer <= 0:
            timer = move_interval()
            step()

    if food:
        food.rotation_y += 90 * time.dt
        food.y = 0.55 + 0.1 * abs(sin(time.time() * 3))

    if 'r' in keys:
        reset()


reset()
app.run()
