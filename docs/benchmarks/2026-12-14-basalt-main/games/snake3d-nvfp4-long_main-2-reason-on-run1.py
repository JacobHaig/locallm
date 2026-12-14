from ursina import *
import random

GRID = 20
CELL = 1.0
BASE_SPEED = 0.18
MIN_SPEED = 0.06

app = Ursina()
window.title = '3D Snake'
window.border_color = solid_black

# ---------- Camera ----------
camera.position = (0, 24, 22)
camera.rotation = (52, 0, 0)
DirectionalLight(y=20)
EditorCamera(active=False)

# ---------- Board ----------
board = Entity(
    model='plane', scale=(GRID * CELL, 1, GRID * CELL),
    texture='white_cube', texture_scale=(GRID, GRID),
    color=color.dark_gray, collider=None
)

# checker pattern tiles for readability
for gx in range(GRID):
    for gz in range(GRID):
        if (gx + gz) % 2 == 0:
            Entity(model='plane', scale=(CELL, 1, CELL),
                   position=grid_to_world(gx, gz) if False else (0, 0, 0),
                   color=color.gray(0.35), collider=None) if False else None

# (skip checker: simple dark board is fine)

def grid_to_world(gx, gz):
    return ((gx - GRID / 2 + 0.5) * CELL, 0.25, (gz - GRID / 2 + 0.5) * CELL)

# ---------- Walls ----------
wall_mat = color.rgb(90, 90, 160)
half = GRID * CELL / 2
for pos, scl in [((0, 0.5,  half + 0.25), (GRID * CELL + 1, 1, 0.5)),
                 ((0, 0.5, -half - 0.25), (GRID * CELL + 1, 1, 0.5)),
                 (( half + 0.25, 0.5, 0), (0.5, 1, GRID * CELL + 1)),
                 ((-half - 0.25, 0.5, 0), (0.5, 1, GRID * CELL + 1))]:
    Entity(model='cube', position=pos, scale=scl, color=wall_mat, collider=None)

# ---------- Snake visuals ----------
snake_parts = []
head_entity = None
food_entity = None

def make_snake_mesh():
    global snake_parts, head_entity
    for e in snake_parts:
        destroy(e)
    snake_parts = []
    head_entity = Entity(model='cube', scale=(CELL * 0.95, CELL * 0.95, CELL * 0.95),
                         color=color.green, position=grid_to_world(*snake_body[0]))
    for pos in snake_body[1:]:
        snake_parts.append(Entity(model='cube', scale=(CELL * 0.85, CELL * 0.85, CELL * 0.85),
                                  color=color.green.darken(30),
                                  position=grid_to_world(*pos)))

def spawn_food():
    global food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_set]
    if not free:
        win()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                         color=color.red, position=grid_to_world(fx, fz))
    food_entity.y = 0.35
    food_anim.start()

def food_spin():
    if food_entity and food_entity.enabled:
        food_entity.rotation_y += time.dt * 120

food_anim = Invoke.repeat(food_spin)

# ---------- Game state ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=3, color=color.orange)

snake_body = []
snake_set = set()
direction = (1, 0)
pending_dir = (1, 0)
grow_pending = 0
game_over = False
timer = 0.0

def reset_game():
    global snake_body, snake_set, direction, pending_dir, grow_pending
    global game_over, timer, food_entity
    game_over = False
    msg_text.text = ''
    food_entity = None
    snake_body = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    snake_set = set(snake_body)
    direction = (1, 0)
    pending_dir = (1, 0)
    grow_pending = 0
    timer = 0.0
    make_snake_mesh()
    spawn_food()
    update_score()

def update_score():
    score_text.text = f'Score: {len(snake_body) - 3}'

def current_speed():
    return max(MIN_SPEED, BASE_SPEED - (len(snake_body) - 3) * 0.008)

def set_direction(d):
    global pending_dir
    # disallow 180-degree reversal
    if (d[0] + direction[0], d[1] + direction[1]) == (0, 0):
        return
    pending_dir = d

def input(key):
    if key in ('up arrow', 'w'):
        set_direction((0, -1))
    elif key in ('down arrow', 's'):
        set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        set_direction((1, 0))
    elif key == 'r':
        reset_game()

def end_game():
    global game_over
    game_over = True
    msg_text.text = 'GAME OVER\nPress R to restart'
    msg_text.color = color.red

def win():
    global game_over
    game_over = True
    msg_text.text = 'YOU WIN!\nPress R to play again'
    msg_text.color = color.green

def step():
    global snake_body, snake_set, direction, grow_pending

    direction = pending_dir
    hx, hz = snake_body[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    new_head = (nx, nz)
    # tail cell is fine if not growing
    tail_free = new_head == snake_body[-1] and grow_pending == 0
    if new_head in snake_set and not tail_free:
        end_game()
        return

    snake_body.insert(0, new_head)
    snake_set.add(new_head)

    if new_head == (int(food_entity.x / CELL + GRID / 2 - 0.5),
                    int(food_entity.z / CELL + GRID / 2 - 0.5)) if food_entity else False:
        grow_pending += 1
        spawn_food()
        update_score()

    if grow_pending > 0:
        grow_pending -= 1
    else:
        old = snake_body.pop()
        # remove old tail cell from set (keep if head occupies it, shouldn't happen)
        if old not in snake_body:
            snake_set.discard(old)

    # update visuals
    head_entity.position = grid_to_world(*snake_body[0])
    head_entity.rotation_y = {
        (1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): -90
    }.get(direction, 0)

    # rebuild body meshes if needed
    body_cells = snake_body[1:]
    if len(body_cells) > len(snake_parts):
        for pos in body_cells[len(snake_parts):]:
            snake_parts.append(Entity(model='cube',
                                      scale=(CELL * 0.85, CELL * 0.85, CELL * 0.85),
                                      color=color.green.darken(30),
                                      position=grid_to_world(*pos)))
    elif len(body_cells) < len(snake_parts):
        for e in snake_parts[len(body_cells):]:
            destroy(e)
        snake_parts = snake_parts[:len(body_cells)]

    for part, pos in zip(snake_parts, body_cells):
        part.position = grid_to_world(*pos)

def update():
    global timer
    if game_over:
        return
    timer += time.dt
    speed = current_speed()
    while timer >= speed:
        timer -= speed
        speed = current_speed()
        step()
        if game_over:
            break

reset_game()
app.run()
