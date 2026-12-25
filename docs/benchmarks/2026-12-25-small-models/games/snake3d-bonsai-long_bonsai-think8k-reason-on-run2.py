from ursina import Ursina, box, text, color, camera, hold_key_down
import random

ursina = Ursina()

# ---------------- configuration ----------------
GRID = 20
BASE_STEP = 0.16
MIN_STEP = 0.06
SPEEDUP_PER_FOOD = 0.004

DIRS = {
    'up': (0, -1),
    'down': (0, 1),
    'left': (-1, 0),
    'right': (1, 0),
}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

HEAD_COLOR = color(0.4, 0.95, 0.45)
BODY_COLORS = [color(0.30, 0.85, 0.40), color(0.25, 0.80, 0.35)]
FOOD_COLOR = color(1.0, 0.35, 0.2)
WALL_COLOR = color(0.55, 0.65, 0.85)

# ---------------- board ----------------
box(scale=(GRID, 0.2, GRID), color=color(0.15, 0.18, 0.26), y=-0.1)
line_color = color(0.24, 0.28, 0.38)
for i in range(GRID + 1):
    p = i - GRID / 2
    box(scale=(0.06, 0.21, GRID), color=line_color, position=(p, 0, 0))
    box(scale=(GRID, 0.21, 0.06), color=line_color, position=(0, 0, p))

for pos in [
    (0, 0.5, -GRID / 2 - 0.1),
    (0, 0.5, GRID / 2 + 0.1),
    (-GRID / 2 - 0.1, 0.5, 0),
    (GRID / 2 + 0.1, 0.5, 0),
]:
    scale = (GRID + 0.4, 1, 0.2) if abs(pos[2]) > 1 else (0.2, 1, GRID + 0.4)
    box(scale=scale, color=WALL_COLOR, position=pos)

camera.position = (0, 20, 16)
camera.look_at((0, 0, 0))

# ---------------- HUD ----------------
score_text = text("Score: 0", color=color.white, scale=4, z=10)
gameover_text = text(
    "Game Over\nPress R to restart",
    color=color.red, scale=5, z=10,
    line_spacing=1.2,
    visible=False,
)
hint_text = text("Arrows / WASD to move", color=color(0.7, 0.7, 0.7), scale=2.5, z=10)
hint_text.position = (0, -3, 0)

# ---------------- game state ----------------
snake = [(9, 9)]
segments = []
direction = 'right'
pending_direction = None
food = None
food_pos = None
score = 0
step_time = BASE_STEP
time_since_step = 0.0
game_over = False
food_rot = 0.0

# ---------------- helpers ----------------
def grid_to_world(x, z):
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def spawn_food():
    global food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    food_pos = random.choice(free)
    food.position = grid_to_world(*food_pos)
    food.visible = True


def create_segment(x, z, is_head=False):
    return box(
        scale=(0.9, 0.9, 0.9),
        color=HEAD_COLOR if is_head else BODY_COLORS[1],
        position=grid_to_world(x, z),
    )


def reset_game():
    global snake, segments, direction, pending_direction, score, step_time
    global time_since_step, game_over, food_rot

    for seg in segments:
        seg.destroy()
    segments.clear()
    snake.clear()
    direction = 'right'
    pending_direction = None
    score = 0
    step_time = BASE_STEP
    time_since_step = 0.0
    game_over = False
    food_rot = 0.0

    snake.append((9, 9))
    segments.append(create_segment(9, 9, is_head=True))
    spawn_food()

    score_text.text = f"Score: {score}"
    gameover_text.visible = False
    hint_text.visible = True


# ---------------- gameplay ----------------
def step():
    global score, step_time, time_since_step, game_over, pending_direction, direction

    if pending_direction is not None and pending_direction != OPPOSITE[direction]:
        direction = pending_direction
    pending_direction = None

    hx, hz = snake[0]
    dx, dz = DIRS[direction]
    nx, nz = hx + dx, hz + dz

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    will_eat = (nx, nz) == food_pos
    body = snake[1:] if will_eat else snake[1:-1]
    if (nx, nz) in body:
        end_game()
        return

    if will_eat:
        score += 1
        step_time = max(MIN_STEP, BASE_STEP - score * SPEEDUP_PER_FOOD)
        snake.insert(0, (nx, nz))
        segments.append(create_segment(nx, nz))
        spawn_food()
    else:
        snake.insert(0, (nx, nz))
        snake.pop()

    for i, (x, z) in enumerate(snake):
        segments[i].position = grid_to_world(x, z)

    score_text.text = f"Score: {score}"
    time_since_step = 0.0


def end_game():
    global game_over
    game_over = True
    gameover_text.visible = True
    hint_text.visible = False


# ---------------- input ----------------
KEYS = {
    'up': ('arrowup', 'w'),
    'down': ('arrowdown', 's'),
    'left': ('arrowleft', 'a'),
    'right': ('arrowright', 'd'),
    'r': ('r',),
}
key_held = {name: False for name in KEYS}


def key_pressed(name):
    held = any(hold_key_down(k) for k in KEYS[name])
    if held and not key_held[name]:
        key_held[name] = True
        return True
    key_held[name] = held
    return False


# ---------------- main loop ----------------
def update():
    global food_rot, time_since_step

    if not game_over:
        for name in ('up', 'down', 'left', 'right'):
            if key_pressed(name) and name != OPPOSITE[direction]:
                pending_direction = name

        time_since_step += dt
        if time_since_step >= step_time:
            step()

        food_rot += dt * 2.5
        food.rotation.y = food_rot

    elif key_pressed('r'):
        reset_game()


reset_game()
