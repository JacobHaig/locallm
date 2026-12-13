from ursina import *
import random
from collections import deque

GRID = 20
HALF = GRID / 2.0


def cell_to_world(x, y):
    return Vec3(x - HALF + 0.5, 0.5, y - HALF + 0.5)


app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False

EditorCamera.active = False
camera.position = (0, -16, 18)
camera.rotation_x = 45
camera.fov = 55

# ---- board ----
floor = Entity(model='plane', scale=GRID, color=color.rgb(30, 70, 35), y=0)

for i in range(GRID + 1):
    p = -HALF + i
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.02, 0),
           color=color.rgb(45, 100, 50))
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.02, p),
           color=color.rgb(45, 100, 50))

wall_color = color.rgb(90, 90, 105)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -HALF - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, HALF + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-HALF - 0.25, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(HALF + 0.25, 0.5, 0), color=wall_color)

# ---- entities ----
food_entity = Entity(model='cube', color=color.orange, scale=0.8, y=0.5)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
gameover_text = Text(text='GAME OVER - press R to restart', origin=(0, 0),
                     position=(0, -0.1), scale=2, color=color.red)
gameover_text.enabled = False

# ---- state ----
snake_cells = deque()
snake_entities = []
direction = Vec2(1, 0)
pending_direction = Vec2(1, 0)
food_cell = (0, 0)
score = 0
game_over = False
move_delay = 0.25
step_timer = 0.0


def spawn_food():
    global food_cell
    while True:
        c = (random.randrange(GRID), random.randrange(GRID))
        if c not in snake_cells:
            food_cell = c
            break
    food_entity.position = cell_to_world(*food_cell)


def reset_game():
    global snake_cells, snake_entities, direction, pending_direction
    global score, game_over, move_delay, step_timer

    for ent in snake_entities:
        destroy(ent)
    snake_entities = []
    snake_cells = deque([(10, 10), (9, 10), (8, 10)])

    for i, cell in enumerate(snake_cells):
        col = color.lime if i == 0 else color.green
        snake_entities.append(Entity(model='cube', scale=0.9, color=col,
                                     y=0.5, position=cell_to_world(*cell)))

    direction = Vec2(1, 0)
    pending_direction = Vec2(1, 0)
    score = 0
    game_over = False
    move_delay = 0.25
    step_timer = 0.0
    gameover_text.enabled = False
    score_text.text = 'Score: 0'
    spawn_food()


def step():
    global direction, score, game_over, move_delay

    direction = pending_direction
    head = snake_cells[0]
    new = (head[0] + int(direction.x), head[1] + int(direction.y))

    eating = (new == food_cell)

    body = list(snake_cells)
    if not eating:
        body.pop()  # the tail cell will move away this tick

    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID) or new in body:
        game_over = True
        gameover_text.enabled = True
        return

    snake_cells.appendleft(new)
    if eating:
        score += 1
        move_delay = max(0.06, 0.25 - score * 0.006)
        tail = snake_entities[-1].position
        snake_entities.append(Entity(model='cube', scale=0.9, color=color.green,
                                     y=0.5, position=tail))
        spawn_food()
    else:
        snake_cells.pop()

    for ent, cell in zip(snake_entities, snake_cells):
        ent.position = cell_to_world(*cell)

    score_text.text = f'Score: {score}'


def update():
    global step_timer
    if not game_over:
        step_timer += time.dt
        if step_timer >= move_delay:
            step_timer = 0.0
            step()


def input(key):
    global pending_direction

    if key == 'r':
        reset_game()
        return
    if game_over:
        return

    if key in ('up arrow', 'w'):
        new = Vec2(0, 1)
    elif key in ('down arrow', 's'):
        new = Vec2(0, -1)
    elif key in ('left arrow', 'a'):
        new = Vec2(-1, 0)
    elif key in ('right arrow', 'd'):
        new = Vec2(1, 0)
    else:
        return

    if new != direction.opposite():
        pending_direction = new


reset_game()
app.run()
