from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 18, 32)
scene.background.color = color.rgb(18, 18, 32)

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgba(255, 255, 255, 0.3))

camera.position = (0, 20, -18)
camera.rotation = (50, 0, 0)

# ---- Board ----
floor = Entity(model='cube', scale=(GRID, 1, GRID), y=-0.5,
               color=color.rgb(45, 95, 45))
wall_color = color.rgb(100, 100, 125)
Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID), color=wall_color)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer - R to restart',
                 position=(-0.6, -0.45), scale=1.2, color=color.rgba(255, 255, 255, 180))
game_over_text = Text(text='GAME OVER', origin=(0, 0), position=(0, 0.05),
                      scale=4, color=color.red)
game_over_text.enabled = False

# ---- Game state ----
snake = []          # list of Entities, head first
cells = []          # list of (x, z), head first
direction = (1, 0)
food = None
food_cell = None
score = 0
interval = 0.25
timer = 0.0
state = 'playing'


def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def make_segment(cell, is_head):
    return Entity(model='cube', scale=0.9,
                  position=cell_pos(*cell),
                  color=color.lime if is_head else color.rgb(30, 180, 60),
                  collider=None)


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in cells]
    if not free:
        end_game('YOU WIN!')
        return
    food_cell = random.choice(free)
    if food:
        food.destroy()
    food = Entity(model='cube', scale=0.8, position=cell_pos(*food_cell),
                  color=color.yellow, collider=None)


def update_score():
    score_text.text = f'Score: {score}'


def end_game(msg='GAME OVER'):
    global state
    state = 'over'
    game_over_text.text = msg
    game_over_text.enabled = True


def restart():
    global snake, cells, direction, food, food_cell, score, interval, timer, state
    for e in snake:
        e.destroy()
    if food:
        food.destroy()
    snake = []
    cells = []
    direction = (1, 0)
    score = 0
    interval = 0.25
    timer = 0.0
    state = 'playing'
    update_score()
    game_over_text.enabled = False
    start_cell = (GRID // 2, GRID // 2)
    for i in range(3):
        c = (start_cell[0] - i, start_cell[1])
        cells.append(c)
        snake.append(make_segment(c, i == 0))
    spawn_food()


def step():
    global direction, score, interval
    hx, hz = cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    new_head = (nx, nz)

    # self collision (tail cell frees up unless we grow)
    body_to_check = cells[:-1] if new_head != food_cell else cells
    if new_head in body_to_check:
        end_game()
        return

    # move: insert new head
    cells.insert(0, new_head)
    head = make_segment(new_head, True)
    snake.insert(0, head)

    if new_head == food_cell:
        score += 1
        update_score()
        interval = max(0.08, 0.25 - score * 0.012)
        spawn_food()
        if state != 'playing':
            return
    else:
        old = cells.pop()
        tail = snake.pop()
        if tail:
            tail.destroy()

    # recolor: head bright, body green
    for i, e in enumerate(snake):
        e.color = color.lime if i == 0 else color.rgb(30, 180, 60)

    # snap all segments to their cells
    for e, c in zip(snake, cells):
        e.position = cell_pos(*c)


def get_input_direction():
    if held_keys['up arrow'] or held_keys['w']:
        return (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        return (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        return (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        return (1, 0)
    return None


def update():
    global direction, timer

    if food:
        food.rotation_y += 120 * time.dt
        food.rotation_x += 60 * time.dt
        food.y = 0.6 + 0.15 * abs(sin(time.real_time * 4))

    if held_keys['r']:
        restart()
        return

    if state == 'playing':
        d = get_input_direction()
        if d and (d[0] != -direction[0] or d[1] != -direction[1]):
            direction = d

        timer += time.dt
        while timer >= interval and state == 'playing':
            timer -= interval
            step()


restart()
app.run()
