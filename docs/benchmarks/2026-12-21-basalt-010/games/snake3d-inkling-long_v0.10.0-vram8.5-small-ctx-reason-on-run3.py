from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2
BASE_STEP = 0.18
MIN_STEP = 0.06

app = Ursina()
window.title = 'Snake'

camera.position = (0, 19, 13)
camera.fov = 60
try:
    camera.look_at(0, 0, 0)
except Exception:
    camera.rotation = (58, 0, 0)

base = Entity(model='cube', color='#151827', scale=(GRID, 0.4, GRID), position=(0, -0.21, 0))
for k in range(GRID + 1):
    p = k - GRID / 2
    Entity(model='cube', color='#2b2f44', scale=(0.05, 0.03, GRID), position=(p, 0.02, 0))
    Entity(model='cube', color='#2b2f44', scale=(GRID, 0.03, 0.05), position=(0, 0.02, p))

wall_color = '#6d6f7f'
Entity(model='cube', color=wall_color, scale=(GRID + 0.8, 0.8, 0.35), position=(0, 0.4, GRID / 2 + 0.2))
Entity(model='cube', color=wall_color, scale=(GRID + 0.8, 0.8, 0.35), position=(0, 0.4, -GRID / 2 - 0.2))
Entity(model='cube', color=wall_color, scale=(0.35, 0.8, GRID + 0.8), position=(GRID / 2 + 0.2, 0.4, 0))
Entity(model='cube', color=wall_color, scale=(0.35, 0.8, GRID + 0.8), position=(-GRID / 2 - 0.2, 0.4, 0))

score_text = Text(text='Score: 0', position=(-0.9, 0.42), scale=3, color='#ffffff', parent=canvas)
controls_text = Text(text='Arrow keys / WASD steer  |  R restart', position=(0, -0.42), scale=2, color='#cccccc', parent=canvas)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=5, color='#ff4d4d', parent=canvas)
game_over_text.visible = False

food = Entity(model='cube', color='#ff3b3b', scale=0.75, position=(0, 0.45, 0))

snake_cells = []
snake_meshes = []
current_dir = (1, 0)
pending_dir = (1, 0)
food_cell = (0, 0)
score = 0
step_time = BASE_STEP
timer = 0
running = False


def world_pos(cell):
    return (cell[0] - HALF, 0.5, cell[1] - HALF)


def make_segment(cell):
    return Entity(model='cube', color='#2fd16a', scale=0.82, position=world_pos(cell))


def update_score_text():
    score_text.text = f'Score: {score}'


def game_over(msg='GAME OVER\nPress R to restart'):
    global running
    running = False
    game_over_text.text = msg
    game_over_text.visible = True


def spawn_food():
    global food_cell, running
    occupied = set(snake_cells)
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    if not free:
        food.visible = False
        game_over('YOU WIN\nPress R to restart')
        return
    food_cell = random.choice(free)
    food.visible = True
    food.position = world_pos(food_cell)


def reset():
    global snake_cells, snake_meshes, current_dir, pending_dir, score, step_time, timer, running
    for mesh in snake_meshes:
        mesh.destroy()
    snake_meshes = []
    snake_cells = [(9, 10), (8, 10), (7, 10)]
    for cell in snake_cells:
        snake_meshes.append(make_segment(cell))
    current_dir = (1, 0)
    pending_dir = (1, 0)
    score = 0
    step_time = BASE_STEP
    timer = 0
    running = True
    update_score_text()
    game_over_text.visible = False
    spawn_food()


def step():
    global snake_cells, snake_meshes, current_dir, score, step_time
    current_dir = pending_dir
    head = snake_cells[0]
    new_head = (head[0] + current_dir[0], head[1] + current_dir[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return

    will_eat = new_head == food_cell

    if will_eat:
        if new_head in set(snake_cells):
            game_over()
            return
        old_tail = snake_cells[-1]
        snake_meshes.append(make_segment(old_tail))
        snake_cells = [new_head] + snake_cells
        score += 1
        step_time = max(MIN_STEP, step_time * 0.94)
        update_score_text()
        spawn_food()
    else:
        blocked = set(snake_cells[:-1])
        if new_head in blocked:
            game_over()
            return
        snake_cells = [new_head] + snake_cells[:-1]

    for i, cell in enumerate(snake_cells):
        snake_meshes[i].position = world_pos(cell)
        snake_meshes[i].color = '#8cff5a' if i == 0 else '#2fd16a'


def input(key):
    global pending_dir
    if key == 'r' or key == 'R':
        reset()
        return
    if not running:
        return

    new_dir = None
    if key in ('up', 'w'):
        new_dir = (0, -1)
    elif key in ('down', 's'):
        new_dir = (0, 1)
    elif key in ('left', 'a'):
        new_dir = (-1, 0)
    elif key in ('right', 'd'):
        new_dir = (1, 0)

    if new_dir is None:
        return
    if new_dir != (-current_dir[0], -current_dir[1]):
        pending_dir = new_dir


def update():
    global timer
    if food.visible:
        food.rotation_y += time.dt * 3
        food.rotation_x += time.dt * 1.5
    if not running:
        return
    timer += time.dt
    if timer >= step_time:
        timer = 0
        step()


reset()
app.run()
