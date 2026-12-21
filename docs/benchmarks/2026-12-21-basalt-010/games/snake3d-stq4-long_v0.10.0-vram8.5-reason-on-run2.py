from ursina import *
import random

GRID = 20
BASE_SPEED = 0.22
MIN_SPEED = 0.06

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, 22)
camera.rotation = (52, 0, 0)

board_group = Group()

def world_pos(cell):
    x, z = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

def build_board():
    Entity(parent=board_group, model='cube', scale=(GRID + 1, 0.4, GRID + 1),
           position=(0, -0.2, 0), color=color.dark_gray,
           texture='white_cube', texture_scale=(1, 1))
    for i in range(GRID + 1):
        Entity(parent=board_group, model='cube', scale=(0.04, 0.02, GRID),
               position=(-GRID / 2 + i, 0.02, 0), color=color.gray)
        Entity(parent=board_group, model='cube', scale=(GRID, 0.02, 0.04),
               position=(0, 0.02, -GRID / 2 + i), color=color.gray)
    for sx, sz in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
        Entity(parent=board_group, model='cube', scale=(0.6, 1.0, 0.6),
               position=(sx * (GRID / 2 + 0.3), 0.5, sz * (GRID / 2 + 0.3)),
               color=color.maroon)

build_board()

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.1,
                  color=color.light_gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.red, origin=(0, 0), enabled=False)

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food_cell = None
food_entity = None
score = 0
alive = True
time_since_step = 0.0

def spawn_food():
    global food_cell, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake]
    if not free:
        game_over()
        return
    food_cell = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                         color=color.red, position=world_pos(food_cell))

def add_segment(cell, is_head=False):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               color=color.green if not is_head else color.dark_green,
               position=world_pos(cell))
    snake_entities.append(e)
    return e

def reset_game():
    global snake, snake_entities, direction, pending_direction
    global score, alive, time_since_step, food_entity, food_cell
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    snake_entities = []
    for i, cell in enumerate(snake):
        add_segment(cell, is_head=(i == 0))
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    alive = True
    time_since_step = 0.0
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    spawn_food()

def current_interval():
    return max(MIN_SPEED, BASE_SPEED - score * 0.006)

def game_over():
    global alive
    alive = False
    game_over_text.text = 'GAME OVER\n\nPress R to restart'
    game_over_text.enabled = True
    if food_entity:
        food_entity.color = color.gray

def try_set_direction(d):
    global pending_direction
    if d[0] == -direction[0] and d[1] == -direction[1]:
        return
    pending_direction = d

def input(key):
    if key in ('up arrow', 'w'):
        try_set_direction((0, -1))
    elif key in ('down arrow', 's'):
        try_set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        try_set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        try_set_direction((1, 0))
    elif key == 'r':
        reset_game()

def step():
    global snake, direction, score, food_cell
    direction = pending_direction
    head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID:
        game_over()
        return

    eating = (head == food_cell)
    body_to_check = snake if eating else snake[:-1]
    if head in body_to_check:
        game_over()
        return

    snake.insert(0, head)
    add_segment(snake[1], is_head=False)
    destroy(snake_entities[0])
    snake_entities[0] = add_segment(head, is_head=True)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        speed_text.text = f'Speed: {1 / current_interval():.1f} steps/s'
        spawn_food()

    for e, cell in zip(snake_entities, snake):
        e.position = world_pos(cell)

def update():
    global time_since_step
    if food_entity and alive:
        food_entity.rotation_y += time.dt * 120
        food_entity.y = 0.5 + sin(time.time() * 4) * 0.15

    if not alive:
        return

    time_since_step += time.dt
    interval = current_interval()
    while time_since_step >= interval and alive:
        time_since_step -= interval
        step()

reset_game()
app.run()
