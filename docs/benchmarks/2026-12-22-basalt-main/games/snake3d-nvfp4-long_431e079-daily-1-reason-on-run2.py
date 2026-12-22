from ursina import *
import random

GRID = 20
HALF = GRID / 2.0

app = Ursina(title='3D Snake', fullscreen=False)

camera.position = (0, 20, 16)
camera.look_at(Vec3(0, 0, 0))
DirectionalLight(y=20, rotation=(50, 30, 0))

# ---------- board ----------
board = Entity(model='cube', scale=(GRID, 1, GRID), y=-0.5, color=color.rgb(45, 95, 45))
# checker overlay for readability
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(x - HALF + 0.5, 0.01, z - HALF + 0.5),
                   color=color.rgb(55, 110, 55))

# low walls around the border
wall_color = color.rgb(90, 90, 90)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -HALF - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, HALF + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(-HALF - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(HALF + 0.5, 0.5, 0), color=wall_color)

# ---------- HUD ----------
score_text = Text(parent=camera, text='Score: 0', position=(-0.85, 0.45),
                  scale=2, color=color.white)
game_over_text = Text(parent=camera, text='GAME OVER\npress R to restart',
                      position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)

# ---------- game state ----------
def cell_to_world(cx, cz):
    return (cx - HALF + 0.5, 0.5, cz - HALF + 0.5)

snake_cells = []
snake_entities = []
food_entity = None
direction = (0, -1)
pending_dir = (0, -1)
score = 0
step_time = 0.25
timer = 0.0
game_over = False

def spawn_food():
    global food_entity
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        return
    cx, cz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.8, color=color.red,
                         position=cell_to_world(cx, cz))

def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True

def reset():
    global snake_cells, snake_entities, food_entity, direction, pending_dir
    global score, step_time, timer, game_over
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake_cells = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    pending_dir = (0, -1)
    score = 0
    step_time = 0.25
    timer = 0.0
    game_over = False
    game_over_text.enabled = False
    snake_entities = []
    for cx, cz in snake_cells:
        col = color.lime if (cx, cz) == snake_cells[0] else color.green
        snake_entities.append(Entity(model='cube', color=col,
                                     position=cell_to_world(cx, cz)))
    spawn_food()
    score_text.text = f'Score: {score}'

def update_speed():
    global step_time
    step_time = max(0.08, 0.25 - score * 0.008)

def step():
    global direction, pending_dir, score

    # accept turn unless it directly reverses current direction
    nd = pending_dir
    if not (nd[0] == -direction[0] and nd[1] == -direction[1]):
        direction = nd

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    grew = (nx, nz) == (food_entity.x + HALF - 0.5, food_entity.z + HALF - 0.5) \
        if food_entity else False

    body_to_check = snake_cells if grew else snake_cells[:-1]
    if (nx, nz) in body_to_check:
        end_game()
        return

    snake_cells.insert(0, (nx, nz))

    if grew:
        # new segment appears at the old tail cell
        tx, tz = snake_cells[-1]
        snake_entities.append(Entity(model='cube', color=color.green,
                                     position=cell_to_world(tx, tz)))
        score += 1
        update_speed()
        spawn_food()
        score_text.text = f'Score: {score}'
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())

    # reposition meshes
    for i, (cx, cz) in enumerate(snake_cells):
        wx, wy, wz = cell_to_world(cx, cz)
        snake_entities[i].position = (wx, wy, wz)
        snake_entities[i].color = color.lime if i == 0 else color.green

def update():
    global timer
    if game_over:
        return
    timer += time.dt
    while timer >= step_time:
        timer -= step_time
        step()
        if game_over:
            break

def on_key_press(key, mod):
    global direction, pending_dir
    if key == 'r':
        reset()
        return
    if game_over:
        return
    mapping = {
        'w': (0, -1), 'up arrow': (0, -1),
        's': (0, 1), 'down arrow': (0, 1),
        'a': (-1, 0), 'left arrow': (-1, 0),
        'd': (1, 0), 'right arrow': (1, 0),
    }
    if key in mapping:
        pending_dir = mapping[key]

reset()
app.run()
