from ursina import *
import random

GRID = 20
BASE_STEP = 0.22
MIN_STEP = 0.07


def cell_to_world(gx, gy):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (0, 22, -20)
camera.rotation = (-50, 0, 0)

# --- board ---
Entity(model='plane', scale=GRID, color=Color(0.16, 0.42, 0.22))

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.01, 0), color=color.gray.darken(0.6))
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.01, p), color=color.gray.darken(0.6))

# --- walls ---
wall_color = color.rgb(120, 60, 50)
off = GRID / 2 + 0.25
Entity(model='cube', scale=(GRID + 1, 1.6, 0.5), position=(0, 0.8, off), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.6, 0.5), position=(0, 0.8, -off), color=wall_color)
Entity(model='cube', scale=(0.5, 1.6, GRID + 1), position=(off, 0.8, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.6, GRID + 1), position=(-off, 0.8, 0), color=wall_color)

# --- entities ---
snake_entities = []
food = Entity(model='cube', scale=0.8, color=color.red)

score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, color=color.white)
message_text = Text(text='', position=(0, 0), scale=3, color=color.white, anchor_center=True)

# --- state ---
snake = []
direction = (1, 0)
next_direction = (1, 0)
food_cell = None
score = 0
timer = 0
alive = False
step_time = BASE_STEP


def get_step_time():
    return max(MIN_STEP, BASE_STEP - score * 0.008)


def spawn_food():
    global food_cell
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        food_cell = None
        food.enabled = False
        game_over('You win!')
        return
    food_cell = random.choice(free)
    food.position = cell_to_world(*food_cell)
    food.enabled = True


def set_direction(dx, dy):
    global next_direction
    if (dx, dy) != (-direction[0], -direction[1]):
        next_direction = (dx, dy)


def game_over(msg):
    global alive
    alive = False
    message_text.text = msg + '\nPress R to restart'


def reset():
    global snake, direction, next_direction, score, timer, alive, step_time
    for e in snake_entities:
        e.destroy()
    snake_entities.clear()
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    timer = 0
    alive = True
    step_time = get_step_time()
    message_text.text = ''
    score_text.text = 'Score: 0'
    for i, (gx, gy) in enumerate(snake):
        e = Entity(model='cube', scale=0.9, position=cell_to_world(gx, gy),
                   color=color.green if i else color.lime)
        snake_entities.append(e)
    spawn_food()


def step():
    global direction, food_cell, score, step_time
    direction = next_direction
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]
    eats = (nx, ny) == food_cell

    if not (0 <= nx < GRID and 0 <= ny < GRID):
        game_over('Crashed into the wall!')
        return

    body_to_check = snake if eats else snake[:-1]
    if (nx, ny) in body_to_check:
        game_over('Crashed into yourself!')
        return

    snake.insert(0, (nx, ny))
    if eats:
        score += 1
        e = Entity(model='cube', scale=0.9, position=cell_to_world(nx, ny), color=color.lime)
        snake_entities.insert(0, e)
        spawn_food()
    else:
        snake.pop()
        snake_entities.pop().destroy()

    for e, (gx, gy) in zip(snake_entities, snake):
        e.position = cell_to_world(gx, gy)
    snake_entities[0].color = color.lime

    step_time = get_step_time()
    score_text.text = f'Score: {score}'


def update():
    global timer
    if alive:
        timer += time.dt
        if timer >= step_time:
            timer = 0
            step()


def input(key):
    if key in ('w', 'up arrow'):
        set_direction(0, 1)
    elif key in ('s', 'down arrow'):
        set_direction(0, -1)
    elif key in ('a', 'left arrow'):
        set_direction(-1, 0)
    elif key in ('d', 'right arrow'):
        set_direction(1, 0)
    elif key == 'r':
        reset()
    elif key == 'escape':
        application.quit()


reset()
app.run()
