from ursina import *
import random

GRID = 20
HALF = GRID / 2
SPEED_START = 0.18
SPEED_MIN = 0.06

def cell_pos(cell):
    return Vec3(cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)

app = Ursina()
window.title = '3D Snake'
scene.color = color.rgb(15, 15, 25)
scene.background_color = color.rgb(15, 15, 25)

# ---------------- Board ----------------
board = Entity(model='plane', texture='white_cube', scale=(GRID, 1, GRID),
               y=0, color=color.rgb(46, 96, 54), double_sided=True)

# subtle grid lines
for i in range(GRID + 1):
    p = i - HALF
    Entity(model='cube', position=(p, 0.01, 0), scale=(0.03, 0.02, GRID),
           color=color.rgb(35, 80, 42), unlit=True)
    Entity(model='cube', position=(0, 0.01, p), scale=(GRID, 0.02, 0.03),
           color=color.rgb(35, 80, 42), unlit=True)

# ---------------- Walls ----------------
wall_color = color.rgb(90, 90, 120)
Entity(model='cube', position=(0, 0.5, HALF + 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, -HALF - 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(HALF + 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)
Entity(model='cube', position=(-HALF - 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)

# ---------------- Camera ----------------
editor_camera = Entity()
camera.position = (0, 24, -20)
camera.rotation = (45, 0, 0)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.9),
                  origin=((-0.5, -0.5)), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, enabled=False)

# ---------------- Game state ----------------
snake = []
direction_queue = []
seg_entities = []
head_entity = None
food_pos = None
food_entity = None
score = 0
step_time = SPEED_START
step_timer = 0.0
game_over = False


def make_segment_entity():
    return Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.rgb(60, 180, 75))


def spawn_food():
    global food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    food_pos = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.85, color=color.rgb(230, 60, 60))
    food_entity.position = cell_pos(food_pos)


def reset_game():
    global snake, direction_queue, score, step_time, step_timer, game_over
    # clear old segments
    for e in seg_entities:
        destroy(e)
    seg_entities.clear()

    snake = [(10, 9), (9, 9), (8, 9)]
    direction_queue = []
    score = 0
    step_time = SPEED_START
    step_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.enabled = False

    # create entities matching snake length
    for i, _ in enumerate(snake):
        seg_entities.append(make_segment_entity())
    sync_segments()
    spawn_food()


def sync_segments():
    while len(seg_entities) < len(snake):
        seg_entities.append(make_segment_entity())
    while len(seg_entities) > len(snake):
        destroy(seg_entities.pop())
    for i, (ent, cell) in enumerate(zip(seg_entities, snake)):
        ent.position = cell_pos(cell)
        ent.color = color.rgb(60, 220, 90) if i == 0 else color.rgb(40, 150, 70)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def move_snake():
    global score, step_time

    # apply queued direction
    if direction_queue:
        direction_queue.pop(0)

    dx, dz = direction_queue[0] if direction_queue else (1, 0)
    head = snake[0]
    new_head = (head[0] + dx, head[1] + dz)

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return

    eating = (new_head == food_pos)

    # self collision (tail cell moves away unless we grow)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(SPEED_MIN, SPEED_START - score * 0.004)
        sync_segments()  # grows by one
        spawn_food()
    else:
        snake.pop()
        sync_segments()


def input(key):
    if game_over:
        return
    current = direction_queue[-1] if direction_queue else (1, 0)

    def try_set(d):
        if (d[0] == -current[0] and d[1] == -current[1]) or d == current:
            return
        if len(direction_queue) < 3:
            direction_queue.append(d)

    if key in ('up arrow', 'w'):
        try_set((0, 1))
    elif key in ('down arrow', 's'):
        try_set((0, -1))
    elif key in ('left arrow', 'a'):
        try_set((-1, 0))
    elif key in ('right arrow', 'd'):
        try_set((1, 0))


def update():
    global step_timer
    if food_entity is not None:
        food_entity.rotation.y += time.dt * 120
        food_entity.y = 0.55 + 0.1 * sin(time.time() * 5)

    if game_over:
        if held_keys['r']:
            reset_game()
        return

    step_timer += time.dt
    if step_timer >= step_time:
        step_timer = 0.0
        move_snake()


reset_game()
app.run()
