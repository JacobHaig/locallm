from ursina import *
import random

# ---------------- Constants ----------------
GRID = 20
HALF = GRID // 2
START_STEP_TIME = 0.18
MIN_STEP_TIME = 0.07
SPEEDUP_PER_FOOD = 0.004

app = Ursina()
window.title = '3D Snake'
window.borderless = False
window.color = color.rgb(15, 15, 25)
EditorCamera.active = False

# ---------------- Camera & Lights ----------------
Camera.position = (0, 20, 16)
Camera.rotation = (50, 0, 0)

DirectionalLight(position=(10, 20, 10), shadows=True)
AmbientLight(color=color.rgb(120, 120, 140), intensity=0.5)

# ---------------- Board ----------------
for gx in range(GRID):
    for gz in range(GRID):
        c = color.rgb(45, 45, 65) if (gx + gz) % 2 == 0 else color.rgb(58, 58, 82)
        Entity(model='cube',
               position=(gx - HALF + 0.5, -0.05, gz - HALF + 0.5),
               scale=(1, 0.1, 1),
               color=c,
               collider=None)

wall_color = color.rgb(130, 130, 170)
walls = [
    Entity(model='cube', position=(0, 0.4, -HALF - 0.5), scale=(GRID + 2, 0.8, 1), color=wall_color, collider=None),
    Entity(model='cube', position=(0, 0.4, HALF + 0.5), scale=(GRID + 2, 0.8, 1), color=wall_color, collider=None),
    Entity(model='cube', position=(-HALF - 0.5, 0.4, 0), scale=(1, 0.8, GRID + 2), color=wall_color, collider=None),
    Entity(model='cube', position=(HALF + 0.5, 0.4, 0), scale=(1, 0.8, GRID + 2), color=wall_color, collider=None),
]

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.8, color=color.gold)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      origin=(0, 0), scale=2.5, color=color.red)
game_over_text.enabled = False

# ---------------- Game State ----------------
snake = []            # list of (gx, gz), head first
direction = (1, 0)
step_time = START_STEP_TIME
timer = 0.0
score = 0
game_over = False
changed_dir_this_step = False

snake_entities = []
food = None
food_pos = None


def cell_world(gx, gz):
    return Vec3(gx - HALF + 0.5, 0.45, gz - HALF + 0.5)


def spawn_food():
    global food, food_pos
    free = [(gx, gz) for gx in range(GRID) for gz in range(GRID)
            if (gx, gz) not in snake]
    if not free:
        end_game()  # board full -> win-ish, treat as game over
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.rgb(255, 90, 40),
                      collider=None)
    food.position = cell_world(*food_pos)
    food.y = 0.5


def clear_snake_entities():
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()


def add_segment_entity(head=False):
    e = Entity(model='cube', scale=0.9,
               color=color.rgb(80, 230, 120) if head else color.rgb(40, 170, 90),
               collider=None)
    snake_entities.append(e)
    return e


def new_game():
    global snake, direction, step_time, timer, score
    global game_over, changed_dir_this_step
    clear_snake_entities()

    start_x = HALF
    start_z = HALF
    snake = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
    direction = (1, 0)
    step_time = START_STEP_TIME
    timer = 0.0
    score = 0
    game_over = False
    changed_dir_this_step = False

    # entities: head last so index 0 == tail visually irrelevant
    for i in range(len(snake)):
        add_segment_entity(head=(i == len(snake) - 1))
    sync_entities()

    spawn_food()
    score_text.text = f'Score: {score}'
    game_over_text.enabled = False


def sync_entities():
    for i, (gx, gz) in enumerate(snake):
        snake_entities[i].position = cell_world(gx, gz)


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True
    if food:
        food.enabled = False


def do_step():
    global direction, score, step_time, changed_dir_this_step
    global food, food_pos

    changed_dir_this_step = False

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    # self collision (tail cell is fine if it moves away, but keep simple:
    # check against body except the last segment when not growing)
    body_to_check = snake[:-1]
    if (nx, nz) in body_to_check:
        end_game()
        return

    ate = ((nx, nz) == food_pos)
    snake.insert(0, (nx, nz))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(MIN_STEP_TIME, step_time - SPEEDUP_PER_FOOD)
        add_segment_entity()
        # recolor: newest head is the last added entity; swap colors
        snake_entities[-2].color = color.rgb(40, 170, 90)
        snake_entities[-1].color = color.rgb(80, 230, 120)
        spawn_food()
    else:
        snake.pop()
        add_segment_entity()
        snake_entities.pop(1)
        snake_entities[0].color = color.rgb(40, 170, 90)
        # simpler: rebuild colors each step
        for i in range(len(snake_entities)):
            pass
        # ensure entity count matches snake length
        while len(snake_entities) > len(snake):
            destroy(snake_entities.pop(0))

    sync_entities()


def update():
    global direction, timer, changed_dir_this_step

    if game_over:
        if held_keys['r']:
            new_game()
        return

    # steering
    if not changed_dir_this_step:
        cand = None
        if held_keys['up arrow'] or held_keys['w']:
            cand = (0, -1)
        elif held_keys['down arrow'] or held_keys['s']:
            cand = (0, 1)
        elif held_keys['left arrow'] or held_keys['a']:
            cand = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            cand = (1, 0)

        if cand and (cand[0] != -direction[0] or cand[1] != -direction[1]):
            direction = cand
            changed_dir_this_step = True

    # step timer
    timer += time.dt
    while timer >= step_time and not game_over:
        timer -= step_time
        do_step()

    # food animation
    if food and not game_over:
        food.rotation_y += 90 * time.dt
        food.y = 0.5 + 0.15 * abs(sin(time.time() * 4))


new_game()
app.run()
