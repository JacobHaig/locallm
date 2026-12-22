from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
application.up = Vec3(0, 1, 0)
window.title = '3D Snake'
window.borderless = False

camera.position = (0, 20, 14)
camera.rotation_x = 55
camera.fov = 60

# ---------- board ----------
board = Entity(model='cube', scale=(GRID, 0.4, GRID), position=(0, -0.2, 0),
               color=color.rgb(40, 90, 40), texture='white_cube')

# checker tiles
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(0.96, 0.02, 0.96),
                   position=(x - GRID / 2 + 0.5, 0.02, z - GRID / 2 + 0.5),
                   color=color.rgb(50, 105, 50), collider=None)

# walls
wall_h = 0.8
wall_color = color.rgb(120, 120, 130)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2, -GRID / 2 - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2,  GRID / 2 + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-GRID / 2 - 0.25, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=( GRID / 2 + 0.25, wall_h / 2, 0), color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  origin=(0, 0), color=color.white)
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      origin=(0, 0), color=color.red, enabled=False)
hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                 position=(-0.85, -0.45), scale=1.2, origin=(0, 0),
                 color=color.gray)

# ---------- game state ----------
def cell_to_world(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)

snake_body = []        # list of (cx, cz), head is index 0
snake_entities = []
direction = (0, 1)
next_direction = (0, 1)
food_pos = None
food_entity = None
score = 0
move_delay = 0.25
move_timer = 0.0
game_over = False

def make_segment_entity(cx, cz, is_head):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               position=cell_to_world(cx, cz),
               color=color.lime if is_head else color.green,
               collider=None)
    return e

def spawn_food():
    global food_pos, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in set(snake_body)]
    if not free:
        end_game('YOU WIN!')
        return
    food_pos = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                             position=cell_to_world(*food_pos),
                             color=color.red, collider=None)
    else:
        food_entity.position = cell_to_world(*food_pos)

def reset_game():
    global snake_body, snake_entities, direction, next_direction
    global score, move_delay, move_timer, game_over, food_pos, food_entity
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_body = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    next_direction = (0, -1)
    score = 0
    move_delay = 0.25
    move_timer = 0.0
    game_over = False
    food_pos = None
    for e in snake_entities:
        destroy(e)
    food_entity = None
    for i, (cx, cz) in enumerate(snake_body):
        snake_entities.append(make_segment_entity(cx, cz, i == 0))
    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    spawn_food()

def end_game(msg):
    global game_over
    game_over = True
    game_over_text.text = msg + '\nPress R to restart'
    game_over_text.enabled = True

def set_direction(d):
    if d[0] == -direction[0] and d[1] == -direction[1]:
        return  # no reversing
    global next_direction
    next_direction = d

def on_key_press(key, mod):
    if key == 'r':
        reset_game()
    elif key in ('up arrow', 'w'):
        set_direction((0, -1))
    elif key in ('down arrow', 's'):
        set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        set_direction((1, 0))

def step():
    global snake_body, direction, score, move_delay, food_entity
    direction = next_direction
    hx, hz = snake_body[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game('GAME OVER! You hit a wall.')
        return

    eating = ((nx, nz) == food_pos)

    # self collision (tail cell will move away unless eating)
    check_cells = snake_body[:-1] if not eating else snake_body
    if (nx, nz) in check_cells:
        end_game('GAME OVER! You hit yourself.')
        return

    # move
    snake_body.insert(0, (nx, nz))
    head = make_segment_entity(nx, nz, True)
    snake_entities.insert(0, head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(0.07, 0.25 * (0.96 ** score))
        # re-color previous head
        if len(snake_entities) > 1:
            snake_entities[1].color = color.green
        spawn_food()
    else:
        snake_body.pop()
        tail = snake_entities.pop()
        destroy(tail)
        if len(snake_entities) > 1:
            snake_entities[1].color = color.green

def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    while move_timer >= move_delay and not game_over:
        move_timer -= move_delay
        step()

reset_game()
app.run()
