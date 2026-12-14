from ursina import *
import random

GRID = 20

app = Ursina()
window.color = color.rgb(25, 25, 35)
window.title = '3D Snake'

camera.position = (0, 20, 18)
camera.rotation = (48, 0, 0)

# --- Board ---
floor = Entity(model='plane', scale=GRID, texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(45, 90, 55), y=0)

# Wall border for looks
wall_mat = color.rgb(80, 80, 100)
for (x, z, sx, sz) in [(0, GRID/2 + 0.5, GRID + 2, 1), (0, -GRID/2 - 0.5, GRID + 2, 1),
                       (GRID/2 + 0.5, 0, 1, GRID), (-GRID/2 - 0.5, 0, 1, GRID)]:
    Entity(model='cube', scale=(sx, 0.6, sz), position=(x, 0.3, z), color=wall_mat)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
title_text = Text(text='3D SNAKE', position=(0, 0.45), scale=1.5, color=color.gold, origin=(0, 0))
gameover_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=2.5,
                     color=color.red, origin=(0, 0), enabled=False)

# --- Game state ---
snake_cells = []
snake_entities = []
direction = Vec3(1, 0, 0)
pending_dir = None
food = None
score = 0
step_time = 0.22
timer = 0.0
game_over = False


def cell_to_world(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)


def make_snake_segment(cx, cz, head=False):
    return Entity(model='cube', scale=0.9, position=cell_to_world(cx, cz),
                  color=color.rgb(60, 200, 80) if head else color.rgb(40, 160, 70))


def spawn_food():
    global food
    if food is not None:
        destroy(food)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    if not free:
        end_game()
        return
    cx, cz = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=cell_to_world(cx, cz),
                  color=color.rgb(230, 60, 60))
    food.rotation_y = 45


def reset_game():
    global snake_cells, snake_entities, direction, pending_dir
    global food, score, step_time, timer, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food is not None:
        destroy(food)
        food = None
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    direction = Vec3(1, 0, 0)
    pending_dir = None
    score = 0
    step_time = 0.22
    timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    gameover_text.enabled = False
    for i, (cx, cz) in enumerate(snake_cells):
        snake_entities.append(make_snake_segment(cx, cz, head=(i == 0)))
    spawn_food()


def end_game():
    global game_over
    game_over = True
    gameover_text.enabled = True


def step():
    global direction, pending_dir, score, snake_cells
    if pending_dir is not None:
        direction = pending_dir
        pending_dir = None

    head_x, head_z = snake_cells[0]
    nx, nz = head_x + int(direction.x), head_z + int(direction.z)

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    eating = (food is not None and (nx, nz) == (food.position.x, food.position.z)) \
             or False
    if eating:
        eating = False  # placeholder, checked properly below

    # proper food check using world position
    if food is not None and Vec3(nx - GRID / 2 + 0.5, 0.5, nz - GRID / 2 + 0.5) == \
            Vec3(round(food.position.x, 3), 0.5, round(food.position.z, 3)):
        eating = True

    # self collision (tail moves away unless growing)
    body_to_check = snake_cells[:-1] if not eating else snake_cells
    if (nx, nz) in body_to_check:
        end_game()
        return

    # move
    snake_cells.insert(0, (nx, nz))
    new_head = make_snake_segment(nx, nz, head=True)
    snake_entities.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.08, step_time - 0.006)
        # recolor old head as body
        if len(snake_entities) > 1:
            snake_entities[1].color = color.rgb(40, 160, 70)
        spawn_food()
    else:
        snake_cells.pop()
        old = snake_entities.pop()
        destroy(old)
        if len(snake_entities) > 1:
            snake_entities[1].color = color.rgb(40, 160, 70)


def input(key):
    global direction, pending_dir
    if game_over:
        if key == 'r':
            reset_game()
        return
    if key in ('up arrow', 'w'):
        candidate = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        candidate = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        candidate = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        candidate = Vec3(1, 0, 0)
    else:
        return
    # ignore direct reversal
    if candidate.x == -direction.x and candidate.z == -direction.z:
        return
    pending_dir = candidate


def update():
    global timer
    if game_over:
        return
    timer += time.dt
    if timer >= step_time:
        timer -= step_time
        step()
    if food is not None:
        food.rotation_y += 90 * time.dt
        food.y = 0.5 + abs(sin(time.time() * 4)) * 0.15


reset_game()
app.run()
