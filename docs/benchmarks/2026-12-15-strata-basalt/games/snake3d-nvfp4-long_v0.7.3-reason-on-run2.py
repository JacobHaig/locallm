from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina(title='3D Snake')
window.size = (1000, 750)
window.fps_counter.enabled = False
window.exit_button.visible = False

Camera.position = (0, 22, -20)
Camera.rotation = (55, 0, 0)
Camera.fov = 60

# ---------- Board ----------
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color(60, 120, 60))

wall_color = color(120, 80, 40)
h = 1.0
walls = [
    Entity(model='cube', scale=(GRID + 1, h, 0.5), y=h / 2, z= GRID / 2 + 0.25, color=wall_color),
    Entity(model='cube', scale=(GRID + 1, h, 0.5), y=h / 2, z=-GRID / 2 - 0.25, color=wall_color),
    Entity(model='cube', scale=(0.5, h, GRID + 1), y=h / 2, x= GRID / 2 + 0.25, color=wall_color),
    Entity(model='cube', scale=(0.5, h, GRID + 1), y=h / 2, x=-GRID / 2 - 0.25, color=wall_color),
]

# ---------- UI ----------
score_text = Text(text='Score: 0', x=-0.85, y=0.45, scale=1.6, origin=(-0.5, 0.5),
                  color=color.white, parent=camera.ui)
msg_text = Text(text='', origin=(0, 0), y=0.35, scale=1.8, color=color.yellow,
                parent=camera.ui)

# ---------- Game state ----------
snake_entities = []
body = []          # list of (col, row), head first
food = None
food_pos = None
direction = Vec3(1, 0, 0)
pending_dir = Vec3(1, 0, 0)
score = 0
game_over = False
timer = 0.0


def cell_to_world(col, row):
    return Vec3((col - GRID / 2 + 0.5) * CELL, 0.5, (row - GRID / 2 + 0.5) * CELL)


def make_segment(col, row, is_head=False):
    e = Entity(model='cube', scale=0.9, position=cell_to_world(col, row),
               color=color.lime if is_head else color.green,
               collider=None)
    snake_entities.append(e)
    return e


def free_cells():
    occupied = set(body)
    return [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]


def spawn_food():
    global food, food_pos
    if food:
        destroy(food)
        food = None
    cells = free_cells()
    if not cells:
        end_game('YOU WIN! Press R to restart')
        return
    food_pos = random.choice(cells)
    food = Entity(model='cube', scale=0.7, position=cell_to_world(*food_pos),
                  color=color.red, collider=None)


def current_interval():
    return max(0.07, 0.22 - 0.008 * score)


def reset():
    global body, direction, pending_dir, score, game_over, timer, msg_text
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    if food:
        destroy(food)
        food = None

    body = [(10, 10), (9, 10), (8, 10)]
    direction = Vec3(1, 0, 0)
    pending_dir = Vec3(1, 0, 0)
    score = 0
    game_over = False
    timer = 0.0
    msg_text.text = 'Arrows / WASD to steer'

    for i, (c, r) in enumerate(body):
        make_segment(c, r, is_head=(i == 0))

    spawn_food()
    score_text.text = f'Score: {score}'


def end_game(message):
    global game_over
    game_over = True
    msg_text.text = f'{message}\nScore: {score}\nPress R to restart'


def step():
    global body, score

    new_head = (body[0][0] + int(pending_dir.x), body[0][1] + int(pending_dir.z))
    eating = (new_head == food_pos)

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game('GAME OVER - You hit the wall!')
        return

    # self collision (tail cell is free unless growing)
    check = body[:-1] if not eating else body
    if new_head in check:
        end_game('GAME OVER - You hit yourself!')
        return

    body.insert(0, new_head)
    head_entity = snake_entities[0]
    head_entity.color = color.green
    new_seg = make_segment(new_head[0], new_head[1], is_head=False)
    head_entity.color = color.lime
    # move old head to body color
    for i, (c, r) in enumerate(body):
        snake_entities[i].position = cell_to_world(c, r)
        snake_entities[i].color = color.lime if i == 0 else color.green

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        body.pop()
        destroy(snake_entities.pop())

    # food bobbing animation handled in update via scale; keep simple
    if food:
        food.rotation_y += 90 * current_interval()


def update():
    global timer, direction, pending_dir

    # steering input
    if not game_over:
        if holder['up arrow'] or holder['w']:
            if direction != Vec3(0, 0, -1):
                pending_dir = Vec3(0, 0, 1)
        elif holder['down arrow'] or holder['s']:
            if direction != Vec3(0, 0, 1):
                pending_dir = Vec3(0, 0, -1)
        elif holder['right arrow'] or holder['d']:
            if direction != Vec3(-1, 0, 0):
                pending_dir = Vec3(1, 0, 0)
        elif holder['left arrow'] or holder['a']:
            if direction != Vec3(1, 0, 0):
                pending_dir = Vec3(-1, 0, 0)

    if game_over:
        return

    timer += time.dt
    interval = current_interval()
    while timer >= interval and not game_over:
        timer -= interval
        direction = pending_dir
        step()

    # simple food animation
    if food:
        food.y = 0.5 + abs(sin(time.time * 4)) * 0.25
        food.rotation_y += 100 * time.dt


def input(key):
    if key == 'r':
        reset()


reset()
app.run()
