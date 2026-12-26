from ursina import *
import random

app = Ursina()

GRID = 20
CELL = 1.0

# ---------- board ----------
def build_board():
    for x in range(GRID):
        for z in range(GRID):
            color = color.rgb(
                random.randint(120, 220),
                random.randint(120, 220),
                random.randint(120, 220),
            )
            Entity(
                model="quad",
                color=color,
                rotation_y=90,
                scale_x=CELL,
                scale_z=CELL,
                position=(x - GRID / 2 + 0.5, 0.08, z - GRID / 2 + 0.5),
            )

build_board()

# ---------- camera (top-down angle) ----------
camera.orthographic = True
camera.fov = 13
camera.position = Vec3(-6.5, 3, 8.5)
camera.look_at(Vec3(0, 0, 0))

# ---------- state ----------
snake = []
snake_entities = []
food_entity = None
head_entity = None
score = 0
game_over = False
direction = (1, 0)
tick = 0.0
tick_interval = 0.135

# ---------- helpers ----------
def free_cells():
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]

def spawn_food():
    global food_pos
    cells = free_cells()
    if not cells:
        return False
    food_pos = random.choice(cells)
    if food_entity:
        food_entity.destroy()
    food_entity = Entity(
        model="cube",
        color=color.lime,
        scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
        position=(food_pos[0] - GRID / 2 + 0.5, 0.5, food_pos[1] - GRID / 2 + 0.5),
    )
    return True

def create_segment(x, z, head=False):
    e = Entity(
        model="cube",
        color=color.rgb(70, 200, 70) if head else color.rgb(40, 140, 40),
        scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
        position=(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5),
    )
    if head:
        global head_entity
        head_entity = e
    snake_entities.append(e)
    return e

def create_snake():
    global snake, snake_entities, head_entity
    snake = [(0, 0), (-1, 0), (-2, 0)]
    snake_entities.clear()
    head_entity = None
    for i, (x, z) in enumerate(snake):
        create_segment(x, z, head=(i == 0))

def step():
    global snake, score, tick, tick_interval, game_over
    head = snake[0]
    dx, dz = direction
    new_head = (head[0] + dx, head[1] + dz)

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        return
    # self collision
    if new_head in snake[1:]:
        game_over = True
        return

    snake.insert(0, new_head)

    if new_head == food_pos:
        score += 1
        tick_interval = max(0.015, 0.135 - score * 0.0028)  # speed increases gradually
        spawn_food()
        # grow: do not remove tail
    else:
        snake.pop()

    for i, (x, z) in enumerate(snake):
        if i < len(snake_entities):
            e = snake_entities[i]
            e.position = (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)
            e.color = color.rgb(70, 200, 70) if i == 0 else color.rgb(40, 140, 40)
        else:
            create_segment(x, z, head=(i == 0))

    if head_entity is None and snake_entities:
        head_entity = snake_entities[0]

def new_game():
    global score, tick, tick_interval, game_over, direction, food_pos, head_entity
    for e in snake_entities:
        e.destroy()
    snake_entities.clear()
    head_entity = None
    food_entity = None
    score = 0
    tick = 0.0
    tick_interval = 0.135
    game_over = False
    direction = (1, 0)
    create_snake()
    spawn_food()

# ---------- score / game over display ----------
score_text = Text(text="Score: 0", position=(-0.72, 0.45), scale=1.4,
                  origin=(-0.5, -0.5), color=color.black)
gameover_text = Text(text="GAME OVER", position=(0, 0.25), scale=2,
                     origin=(0.5, 0.5), color=color.red)

def update_score():
    score_text.text = "Score: {}".format(score)

# ---------- input ----------
def input(key):
    global direction
    if game_over:
        if key in ('r', 'R'):
            new_game()
        return
    if key in ('arrowup', 'w', 'up'):
        if direction[1] != -1:
            direction = (0, 1)
    elif key in ('arrowdown', 's', 'down'):
        if direction[1] != 1:
            direction = (0, -1)
    elif key in ('arrowright', 'd', 'right'):
        if direction[0] != -1:
            direction = (1, 0)
    elif key in ('arrowleft', 'a', 'left'):
        if direction[0] != 1:
            direction = (-1, 0)

# ---------- update loop ----------
def update():
    global tick, game_over
    update_score()
    if game_over:
        return
    tick += time.dt
    while tick >= tick_interval:
        tick -= tick_interval
        step()

# ---------- start ----------
create_snake()
spawn_food()

app.run()
