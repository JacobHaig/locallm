from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Scene setup ----------
AmbientLight(color=color(120, 120, 120))
DirectionalLight(y=45, shadow=False)

camera.position = (0, 26, 20)
camera.rotation_x = 52

# Checkerboard floor
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(20, 90, 40))
for cz in range(GRID):
    for cx in range(GRID):
        if (cx + cz) % 2 == 0:
            Entity(model='plane', scale=(1, 1, 1),
                   position=(cx - GRID / 2 + 0.5, 0.01, cz - GRID / 2 + 0.5),
                   color=color.rgb(28, 110, 52))

# Walls
wall_color = color.rgb(130, 130, 140)
def make_wall(pos, scale):
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

make_wall((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1))
make_wall((0, 0.5,  GRID / 2 + 0.5), (GRID + 2, 1, 1))
make_wall((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID))
make_wall(( GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID))

# ---------- HUD ----------
score_text = Text(parent=camera.ui, text='Score: 0', position=(-0.85, 0.45),
                  scale=1.6, color=color.white)
hint_text = Text(parent=camera.ui,
                 text='Arrows / WASD to steer  |  R to restart',
                 position=(-0.42, -0.46), scale=1.1, color=color.rgba(255, 255, 255, 200))
game_over_text = Text(parent=camera.ui,
                      text='GAME OVER\nPress R to restart',
                      position=(0, 0.05), origin=(0.5, 0.5), scale=2.6,
                      color=color.red, enabled=False)

# ---------- Game state ----------
snake = []            # list of (x, z) grid cells, head first
seg_entities = []
direction = (1, 0)
pending = (1, 0)
food = None
food_entity = None
score = 0
game_over = False
step_acc = 0.0

def world_pos(cell):
    x, z = cell
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

def add_segment(cell, head=False):
    ent = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                 position=world_pos(cell),
                 color=color.rgb(60, 220, 90) if not head else color.rgb(30, 180, 70))
    seg_entities.append(ent)
    snake.append(cell)

def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    food = random.choice(free)
    food_entity = Entity(model='cube', scale=0.7, position=world_pos(food),
                         color=color.rgb(230, 60, 60))

def steps_per_second():
    return min(4.0 + score * 0.25, 12.0)

def new_game():
    global score, game_over, step_acc, direction, pending, food
    for ent in seg_entities:
        destroy(ent)
    seg_entities.clear()
    snake.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None
    score = 0
    game_over = False
    step_acc = 0.0
    direction = (1, 0)
    pending = (1, 0)
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    add_segment((GRID // 2 - 2, GRID // 2), head=True)
    add_segment((GRID // 2 - 3, GRID // 2))
    add_segment((GRID // 2 - 4, GRID // 2))
    seg_entities[0].color = color.rgb(30, 180, 70)
    spawn_food()

def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.enabled = True

def step():
    global direction, pending, score
    direction = pending
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # Wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        trigger_game_over()
        return

    # Self collision (tail cell will vacate unless we grow)
    body_to_check = snake[:-1] if len(snake) > 1 else []
    if (nx, nz) in body_to_check:
        trigger_game_over()
        return

    eating = ((nx, nz) == food)
    old_tail = snake[-1]
    snake.insert(0, (nx, nz))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment(old_tail)  # grow: new tail stays at old tail cell
        destroy(food_entity)
        food_entity = None
        spawn_food()
    else:
        snake.pop()
        destroy(seg_entities.pop())

    # Sync entity positions
    for ent, cell in zip(seg_entities, snake):
        ent.position = world_pos(cell)

def try_set_dir(d):
    global pending
    if (d[0] != -direction[0] or d[1] != -direction[1]) != False or True:
        pass
    # block reversing into yourself
    if d == (-direction[0], -direction[1]):
        return
    pending = d

def update():
    global step_acc
    if game_over:
        return

    if held_keys['up arrow'] or held_keys['w']:
        try_set_dir((0, -1))
    elif held_keys['down arrow'] or held_keys['s']:
        try_set_dir((0, 1))
    elif held_keys['left arrow'] or held_keys['a']:
        try_set_dir((-1, 0))
    elif held_keys['right arrow'] or held_keys['d']:
        try_set_dir((1, 0))

    if food_entity:
        food_entity.rotation_y += time.dt * 120
        food_entity.rotation_x += time.dt * 60

    step_acc += time.dt
    interval = 1.0 / steps_per_second()
    while step_acc >= interval and not game_over:
        step_acc -= interval
        step()

def input(key):
    if key == 'r':
        new_game()

new_game()
app.run()
