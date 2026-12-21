import random
from ursina import *

# ------------------------------------------------------------------ config
GRID       = 20          # board is GRID x GRID cells
BASE_SPEED = 5.0         # steps per second at the start
SPEED_GAIN = 0.30        # extra steps per second per food eaten
MAX_SPEED  = 14.0

# ------------------------------------------------------------------ app
app = Ursina()
window.title = '3D Snake   -   Arrows / WASD to steer,  R restart,  ESC quit'
window.exit_button.visible = False
window.color = color.rgb(15, 17, 25)

camera.position   = (0, 22, -18)
camera.rotation_x = 50
camera.fov        = 65


# ------------------------------------------------------------------ board
def cell_pos(gx, gy):
    """grid cell -> world position"""
    return (gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
       color=color.rgb(35, 48, 58))

grid_color = color.rgb(70, 90, 110)
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.011, 0), color=grid_color)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.011, p), color=grid_color)

wall_color = color.rgb(140, 70, 70)
Entity(model='cube', scale=(GRID + 1.4, 1.0, 0.7), position=(0, 0.5, -(GRID / 2 + 0.7)), color=wall_color)
Entity(model='cube', scale=(GRID + 1.4, 1.0, 0.7), position=(0, 0.5,  (GRID / 2 + 0.7)), color=wall_color)
Entity(model='cube', scale=(0.7, 1.0, GRID + 1.4), position=(-(GRID / 2 + 0.7), 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.7, 1.0, GRID + 1.4), position=( (GRID / 2 + 0.7), 0.5, 0), color=wall_color)

# ------------------------------------------------------------------ actors
food = Entity(model='cube', scale=0.8, color=color.gold,
              position=cell_pos(GRID // 2, GRID // 2 - 4))

score_text = Text(text='', position=(-0.86, 0.44), scale=2, parent=camera,
                  color=color.white)
help_text = Text(text='Arrows / WASD  -  steer      R  -  restart',
                 position=(-0.86, -0.45), scale=1.6, parent=camera,
                 color=color.rgb(190, 200, 215))

over_title = Text(text='', position=(0, 0.10), scale=5.5, parent=camera,
                  origin=(0.5, 0.5), color=color.orange)
over_sub = Text(text='', position=(0, -0.02), scale=2.4, parent=camera,
                origin=(0.5, 0.5), color=color.white)
over_title.enabled = False
over_sub.enabled = False

# ------------------------------------------------------------------ state
snake = []
snake_entities = []
direction = (0, 1)        # committed direction
pending   = (0, 1)        # queued direction
score     = 0
speed     = BASE_SPEED
acc       = 0.0
alive     = True
food_cell = None


# ------------------------------------------------------------------ helpers
def make_segment(gxy, is_head=False, index=0):
    x, z = gxy
    e = Entity(model='cube', scale=0.95 if is_head else 0.85,
               position=cell_pos(x, z))
    if is_head:
        e.color = color.lime
    else:
        e.color = color.green if index % 2 else color.rgb(20, 130, 60)
    return e


def spawn_food():
    global food_cell
    taken = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in taken]
    if not free:
        food_cell = None
        food.enabled = False
        return
    food_cell = random.choice(free)
    food.position = cell_pos(*food_cell)
    food.enabled = True


def update_hud():
    score_text.text = 'Score: {}    Speed: {:.1f}'.format(score, speed)


def die(reason):
    global alive
    alive = False
    over_title.text = 'GAME OVER'
    over_sub.text = reason + '   -   press  R  to restart'
    over_title.enabled = True
    over_sub.enabled = True


def restart():
    global snake, snake_entities, direction, pending, score, speed, acc, alive
    for e in snake_entities:
        destroy(e)
    snake = []
    snake_entities = []
    start = GRID // 2
    snake = [(start, start), (start - 1, start), (start - 2, start)]
    direction = (0, 1)
    pending = (0, 1)
    score = 0
    speed = BASE_SPEED
    acc = 0.0
    alive = True
    over_title.enabled = False
    over_sub.enabled = False
    for i, cell in enumerate(snake):
        snake_entities.append(make_segment(cell, is_head=(i == 0), index=i))
    spawn_food()
    update_hud()


# ------------------------------------------------------------------ game step
def step():
    global direction, score, speed, food_cell
    direction = pending
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if not (0 <= nx < GRID and 0 <= ny < GRID):
        die('You crashed into the wall!')
        return

    growing = (food_cell is not None and (nx, ny) == food_cell)
    body = snake if growing else snake[:-1]
    if (nx, ny) in body:
        die('You bit yourself!')
        return

    snake.insert(0, (nx, ny))
    snake_entities.insert(0, make_segment(snake[0], is_head=True))

    if growing:
        score += 1
        speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_GAIN)
        update_hud()
        spawn_food()
        if food_cell is None:                      # board completely filled
            die('You filled the whole board!')
    else:
        snake.pop()
        destroy(snake_entities.pop())


# ------------------------------------------------------------------ input
KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1), 'z': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    global pending
    if key in ('escape', 'q'):
        application.quit()
        return
    if key in ('r', 'return'):
        restart()
        return
    if key in KEYMAP and alive:
        new = KEYMAP[key]
        if (new[0] == -pending[0] and new[1] == -pending[1]):
            return                       # no 180 degree turn
        pending = new


# ------------------------------------------------------------------ main loop
def update():
    global acc
    food.rotation_y += time.dt * 110
    food.rotation_x += time.dt * 70

    if not alive:
        return

    acc += time.dt
    steps = 0
    while acc >= 1.0 / speed and steps < 5:
        acc -= 1.0 / speed
        steps += 1
        if alive:
            step()


restart()
app.run()
