from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# ---------------- Board ----------------
floor = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.rgb(45, 90, 55), y=0)

wall_h = 1.0
wall_defs = [
    ((0, wall_h / 2,  GRID / 2 + 0.5), (GRID + 2, wall_h, 1)),
    ((0, wall_h / 2, -GRID / 2 - 0.5), (GRID + 2, wall_h, 1)),
    (( GRID / 2 + 0.5, wall_h / 2, 0), (1, wall_h, GRID)),
    ((-GRID / 2 - 0.5, wall_h / 2, 0), (1, wall_h, GRID)),
]
for pos, scale in wall_defs:
    Entity(model='cube', position=pos, scale=scale, color=color.rgb(120, 85, 60))

# ---------------- Camera ----------------
Camera(position=(0, 20, -16), rotation=(55, 0, 0))

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      position=(0, 0), scale=3, color=color.red, enabled=False)

# ---------------- Helpers ----------------
def grid_to_world(p):
    return Vec3(p[0] - GRID / 2 + 0.5, 0.5, p[1] - GRID / 2 + 0.5)

def opposite(d):
    return (-d[0], -d[1])

# ---------------- Game state ----------------
snake = []
snake_entities = []
direction = (1, 0)
direction_queue = []
grow_pending = 0
score = 0
alive = True
step_timer = 0.0

food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red, y=0.5)

def step_interval():
    return max(0.07, 0.20 - score * 0.004)

def add_segment_entity():
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95), color=color.green, y=0.5)
    snake_entities.append(e)
    return e

def spawn_food():
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game(win=True)
        return
    fp = random.choice(free)
    food.position = grid_to_world(fp)

def build_snake():
    global snake, snake_entities, direction, direction_queue, grow_pending
    for e in snake_entities:
        destroy(e)
    snake = []
    snake_entities = []
    start = (GRID // 2, GRID // 2)
    snake = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
    direction = (1, 0)
    direction_queue = []
    grow_pending = 0
    for i, p in enumerate(snake):
        e = add_segment_entity()
        e.position = grid_to_world(p)
        e.color = color.lime if i == 0 else color.green

def reset_game():
    global score, alive, step_timer
    score = 0
    alive = True
    step_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    food.enabled = True
    build_snake()
    spawn_food()

def end_game(win=False):
    global alive
    alive = False
    food.enabled = False
    game_over_text.text = 'YOU WIN!\nPress R to restart' if win else 'GAME OVER\nPress R to restart'
    game_over_text.color = color.lime if win else color.red
    game_over_text.enabled = True

def do_step():
    global direction, grow_pending, score, step_timer

    if direction_queue:
        nd = direction_queue.pop(0)
        if nd != opposite(direction):
            direction = nd

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return

    # self collision (tail cell will move away unless we grow)
    body_to_check = snake if grow_pending > 0 else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)
    ate = (new_head == (int(food.position.x + GRID / 2 - 0.5),
                        int(food.position.z + GRID / 2 - 0.5)))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        grow_pending += 1
        spawn_food()
    else:
        snake.pop()

    if grow_pending > 0:
        grow_pending -= 1
        add_segment_entity()

    # sync entities to snake cells
    for i, e in enumerate(snake_entities[:len(snake)]):
        e.position = grid_to_world(snake[i])
        e.color = color.lime if i == 0 else color.green

    step_timer = step_interval()

def read_input():
    candidates = []
    if held_keys['up'] or held_keys['w']:
        candidates.append((0, 1))
    if held_keys['down'] or held_keys['s']:
        candidates.append((0, -1))
    if held_keys['left'] or held_keys['a']:
        candidates.append((-1, 0))
    if held_keys['right'] or held_keys['d']:
        candidates.append((1, 0))
    for nd in candidates:
        if nd != direction and nd != opposite(direction):
            if not direction_queue or direction_queue[-1] != nd:
                direction_queue.append(nd)
            break

def update():
    if not alive:
        if held_keys['r']:
            reset_game()
        return
    read_input()
    step_timer -= time.dt
    if step_timer <= 0:
        do_step()

reset_game()
app.run()
