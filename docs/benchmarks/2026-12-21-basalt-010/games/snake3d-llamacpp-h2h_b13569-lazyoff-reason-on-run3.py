from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 24, -20)
camera.rotation_x = 52

AmbientLight(color=color.rgb(110, 110, 130))
dl = DirectionalLight()
dl.rotation = (50, -40, 0)

# Board
Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.7, color=color.rgb(35, 85, 40))

# Walls
wc = color.rgb(80, 80, 100)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), z= GRID / 2 + 0.25, color=wc)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), z=-GRID / 2 - 0.25, color=wc)
Entity(model='cube', scale=(0.5, 1, GRID + 1), x= GRID / 2 + 0.25, color=wc)
Entity(model='cube', scale=(0.5, 1, GRID + 1), x=-GRID / 2 - 0.25, color=wc)

# Food
food = Entity(model='cube', scale=0.8, y=0.1, color=color.rgb(230, 60, 60))

# UI
score_text = Text('', position=(-0.85, 0.45), scale=1.5, color=color.white, parent=camera.ui)
game_over_text = Text('', position=(0, 0), scale=2, color=color.rgb(255, 80, 80), parent=camera.ui)

# Game state
snake = []
segs = []
direction = (1, 0)
pending = (1, 0)
timer = 0.0
step_time = 0.18
score = 0
game_over = False


def world_pos(cell):
    return (cell[0] - OFF, 0, cell[1] - OFF)


def make_segment(cell, is_head=False):
    return Entity(model='cube', scale=0.9, position=world_pos(cell),
                  color=color.lerp(color.rgb(60, 220, 60), color.rgb(20, 120, 20),
                                   0 if is_head else 1))


def sync_segments():
    while len(segs) < len(snake):
        segs.append(Entity(model='cube', scale=0.9, color=color.rgb(60, 220, 60)))
    while len(segs) > len(snake):
        destroy(segs.pop())
    for i, e in enumerate(segs):
        e.position = world_pos(snake[i])
        if game_over:
            e.color = color.rgb(200, 50, 50) if i == 0 else color.rgb(140, 40, 40)
        else:
            e.color = color.rgb(60, 220, 60) if i == 0 else color.rgb(20, 130, 20)


def spawn_food():
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if free:
        food.position = world_pos(random.choice(free))


def reset():
    global direction, pending, timer, step_time, score, game_over
    for e in segs:
        destroy(e)
    segs.clear()
    snake.extend([(10, 10), (9, 10), (8, 10)])
    direction = (1, 0)
    pending = (1, 0)
    timer = 0.0
    step_time = 0.18
    score = 0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    spawn_food()
    sync_segments()


def try_set(dx, dz):
    global pending
    if (dx, dz) != (-direction[0], -direction[1]):
        pending = (dx, dz)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    sync_segments()


def step():
    global direction, timer, step_time, score
    direction = pending
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # Wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    eating = (nx, nz) == (food.x + OFF, food.z + OFF)

    # Self collision (tail cell is free unless we grow)
    body = snake if eating else snake[:-1]
    if (nx, nz) in body:
        end_game()
        return

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        step_time = max(0.06, step_time * 0.95)
        spawn_food()
    else:
        snake.pop()

    sync_segments()


def update():
    global timer
    if game_over:
        if held_keys['r']:
            reset()
        return

    if held_keys['w'] or held_keys['arrow up']:
        try_set(0, 1)
    if held_keys['s'] or held_keys['arrow down']:
        try_set(0, -1)
    if held_keys['a'] or held_keys['arrow left']:
        try_set(-1, 0)
    if held_keys['d'] or held_keys['arrow right']:
        try_set(1, 0)

    food.rotation_y += time.dt * 120
    food.rotation_x += time.dt * 60

    timer += time.dt
    if timer >= step_time:
        timer = 0.0
        step()


reset()
app.run()
