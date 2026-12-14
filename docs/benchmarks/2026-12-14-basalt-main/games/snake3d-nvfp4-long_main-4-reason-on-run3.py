from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# ---------- camera ----------
scene.camera.position = (0, 20, -16)
scene.camera.look_at(Vec3(0, 0, 2))

# ---------- board ----------
Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.rgb(45, 95, 45))
# subtle grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.03, 0.01, GRID), position=(p, 0.01, 0), color=color.rgb(60, 120, 60))
    Entity(model='cube', scale=(GRID, 0.01, 0.03), position=(0, 0.01, p), color=color.rgb(60, 120, 60))

# walls
wall_color = color.rgb(130, 90, 60)
t = 0.5
Entity(model='cube', scale=(GRID + 2 * t, 1, t), position=(0, 0.5,  GRID / 2 + t / 2), color=wall_color)
Entity(model='cube', scale=(GRID + 2 * t, 1, t), position=(0, 0.5, -GRID / 2 - t / 2), color=wall_color)
Entity(model='cube', scale=(t, 1, GRID), position=( GRID / 2 + t / 2, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(t, 1, GRID), position=(-GRID / 2 - t / 2, 0.5, 0), color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin=(0, 0), scale=2.2, color=color.red)

# ---------- helpers ----------
def grid_to_world(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)

def make_segment(cell, head=False):
    return Entity(model='cube', scale=0.92, position=grid_to_world(cell),
                  color=color.lime if head else color.green,
                  rotation_y=0)

food = Entity(model='cube', scale=0.7, color=color.red)

# ---------- game state ----------
snake = []
snake_entities = []
direction = Vec2(1, 0)
dir_queue = []
score = 0
move_delay = 0.22
tick_accum = 0.0
game_over = False

def spawn_food():
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food.position = grid_to_world(random.choice(free))

def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER  -  Score: {score}\nPress R to restart'

def restart():
    global snake, snake_entities, direction, dir_queue, score, move_delay, tick_accum, game_over
    for e in snake_entities:
        destroy(e)
    snake = [(10, 10), (9, 10), (8, 10)]
    snake_entities = [make_segment(c, head=(i == 0)) for i, c in enumerate(snake)]
    direction = Vec2(1, 0)
    dir_queue = []
    score = 0
    move_delay = 0.22
    tick_accum = 0.0
    game_over = False
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    spawn_food()

def step():
    global direction, score, move_delay, game_over
    # apply one queued turn
    if dir_queue:
        d = dir_queue.pop(0)
        if len(snake) > 1 and d == Vec2(-direction.x, -direction.y):
            pass  # ignore reversal (shouldn't happen, but safe)
        else:
            direction = d

    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.y))

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return

    growing = (new_head == (int(food.position.x + (GRID - 1) / 2),
                            int(food.position.z + (GRID - 1) / 2)))

    # self collision (tail cell will move away unless growing)
    body_to_check = snake[:-1] if not growing else snake
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)
    if growing:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(0.08, move_delay - 0.006)
        snake_entities.append(make_segment(new_head))
        spawn_food()
    else:
        snake.pop()

    # sync entities with grid
    for i, (cell, ent) in enumerate(zip(snake, snake_entities)):
        ent.position = grid_to_world(cell)

# ---------- input ----------
def update():
    global tick_accum
    # spin food
    food.rotation_y += time.dt * 120
    food.rotation_x += time.dt * 60

    # steering
    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = Vec2(0, 1)
    elif held_keys['right arrow'] or held_keys['d']:
        d = Vec2(1, 0)
    elif held_keys['down arrow'] or held_keys['s']:
        d = Vec2(0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        d = Vec2(-1, 0)

    if d is not None and len(dir_queue) < 2:
        last = dir_queue[-1] if dir_queue else direction
        if d != last and d != Vec2(-last.x, -last.y):
            dir_queue.append(d)

    # movement ticks
    if not game_over:
        tick_accum += time.dt
        if tick_accum >= move_delay:
            tick_accum = 0.0
            step()

def input(key):
    if key == 'r' and game_over:
        restart()

restart()
app.run()
