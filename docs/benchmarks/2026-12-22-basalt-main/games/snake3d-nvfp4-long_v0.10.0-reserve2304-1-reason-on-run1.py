import math
from random import randint

from ursina import *
from ursina.shaders import lit_with_shadows_shader

GRID = 20
HALF = GRID / 2
FOOD_COUNT = 3
START_LENGTH = 4
BASE_STEP = 0.28
MIN_STEP = 0.09
SPEEDUP_EVERY = 4


def grid_to_world(x, z):
    return (x - HALF + 0.5, 0.0, z - HALF + 0.5)


def random_free_cell(occupied):
    while True:
        candidate = (randint(0, GRID - 1), randint(0, GRID - 1))
        if candidate not in occupied:
            return candidate


app = Ursina(title='3D Snake')

window.exit_button.visible = False
try:
    window.fps_counter.enabled = False
except Exception:
    pass

try:
    camera.fov = 70
except Exception:
    pass
camera.position = (0, 22, -20)
camera.rotation = (48, 0, 0)

# ---------------------------------------------------------------- board
ground = Entity(model='quad', scale=(34, 34), rotation=(90, 0, 0),
                position=(0, -0.06, 0), color=color.rgb(18, 24, 34))

grid_lines = []
for i in range(GRID + 1):
    coord = i - HALF
    grid_lines.append(Entity(model='cube', scale=(0.035, 0.02, GRID),
                             position=(coord, 0, 0), color=color.rgb(46, 60, 80)))
    grid_lines.append(Entity(model='cube', scale=(GRID, 0.02, 0.035),
                             position=(0, 0, coord), color=color.rgb(46, 60, 80)))

walls = [
    Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, HALF + 0.25),
           color=color.rgb(70, 90, 130)),
    Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -HALF - 0.25),
           color=color.rgb(70, 90, 130)),
    Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(HALF + 0.25, 0.5, 0),
           color=color.rgb(70, 90, 130)),
    Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-HALF - 0.25, 0.5, 0),
           color=color.rgb(70, 90, 130)),
]

# ---------------------------------------------------------------- snake
segments = []
foods = []

score = 0
foods_eaten = 0
game_over = False
direction = Vec3(1, 0, 0)
pending_direction = Vec3(1, 0, 0)
step_timer = 0.0
elapsed = 0.0
current_step = BASE_STEP


def current_step_interval():
    return max(MIN_STEP, BASE_STEP - foods_eaten * 0.012)


def set_direction(new_dir):
    global pending_direction
    if new_dir == direction:
        return
    if new_dir == -direction:
        return
    pending_direction = new_dir


def add_segment(position, head=False):
    seg = Entity(model='cube', scale=0.92, position=grid_to_world(*position),
                 shader=lit_with_shadows_shader,
                 color=color.rgb(70, 220, 120) if head else color.rgb(40, 170, 90))
    seg.grid_position = position
    segments.append(seg)
    return seg


def spawn_food():
    occupied = set(seg.grid_position for seg in segments)
    occupied.update(f.grid_position for f in foods)
    cell = random_free_cell(occupied)
    food = Entity(model='cube', scale=0.7, position=grid_to_world(*cell),
                  color=color.rgb(255, 90, 70), shader=lit_with_shadows_shader)
    food.grid_position = cell
    food.base_y = 0.6
    foods.append(food)


def reset_game():
    global segments, foods, score, foods_eaten, game_over
    global direction, pending_direction, step_timer, elapsed, current_step

    for seg in segments:
        destroy(seg)
    for food in foods:
        destroy(food)
    segments = []
    foods = []

    score = 0
    foods_eaten = 0
    game_over = False
    direction = Vec3(1, 0, 0)
    pending_direction = Vec3(1, 0, 0)
    step_timer = 0.0
    elapsed = 0.0
    current_step = BASE_STEP

    start_x = GRID // 2
    start_z = GRID // 2
    for i in range(START_LENGTH):
        cell = (start_x - i, start_z)
        add_segment(cell, head=(i == 0))

    for _ in range(FOOD_COUNT):
        spawn_food()

    update_score_text()
    game_over_text.enabled = False
    restart_text.enabled = True


def update_score_text():
    score_text.text = 'Score: {}'.format(score)
    window.title = '3D Snake - Score: {}'.format(score)


def do_game_over():
    global game_over
    if game_over:
        return
    game_over = True
    game_over_text.enabled = True
    restart_text.enabled = True


def step():
    global direction, pending_direction, score, foods_eaten, current_step

    direction = pending_direction
    head = segments[0]
    hx, hz = head.grid_position
    nx = hx + int(direction.x)
    nz = hz + int(direction.z)

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        do_game_over()
        return

    new_pos = (nx, nz)

    tail = segments[-1]
    tail_pos = tail.grid_position
    will_eat = any(f.grid_position == new_pos for f in foods)

    body_positions = [seg.grid_position for seg in segments]
    if not will_eat:
        body_positions.pop()
    if new_pos in body_positions:
        do_game_over()
        return

    tail.destroy()
    segments.pop()

    new_head = add_segment(new_pos, head=True)
    new_head.insert_from(segments)
    segments.insert(0, new_head)

    if will_eat:
        eaten = [f for f in foods if f.grid_position == new_pos]
        for f in eaten:
            destroy(f)
        foods = [f for f in foods if f not in eaten]

        score += 1
        foods_eaten += 1
        current_step = current_step_interval()

        add_segment(tail_pos)
        spawn_food()

        update_score_text()


# ---------------------------------------------------------------- UI
score_text = Text(text='Score: 0', position=(0, 5.4, 13), billboard=True,
                  scale=2.2, color=color.white)
game_over_text = Text(text='GAME OVER', position=(0, 3.2, 12), billboard=True,
                      scale=2.6, color=color.rgb(255, 80, 80))
restart_text = Text(text='Press R to restart', position=(0, 1.4, 11), billboard=True,
                    scale=1.8, color=color.rgb(240, 240, 240))
game_over_text.enabled = False

# ---------------------------------------------------------------- input
def input(key):
    if key in ('up arrow', 'w'):
        set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        reset_game()


def update():
    global step_timer, elapsed

    elapsed += time.dt

    for food in foods:
        food.rotation_y += time.dt * 90
        food.y = food.base_y + math.sin(elapsed * 3.0) * 0.18

    if game_over:
        return

    step_timer += time.dt
    interval = current_step
    while step_timer >= interval and not game_over:
        step_timer -= interval
        interval = current_step
        step()


reset_game()

app.run()
