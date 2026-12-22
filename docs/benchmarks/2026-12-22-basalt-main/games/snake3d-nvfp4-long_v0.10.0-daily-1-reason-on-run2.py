from ursina import *
import random

GRID = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0  # steps per second

app = Ursina()
window.title = 'Snake 3D'
window.color = color.rgb(20, 20, 40)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Board ----------
board = Entity(model='plane', scale=(GRID * CELL_SIZE, 1, GRID * CELL_SIZE),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(40, 120, 60), y=0)

# checkerboard overlay
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='plane', scale=(CELL_SIZE, 1, CELL_SIZE),
                   position=(i - GRID / 2 + 0.5, 0.01, j - GRID / 2 + 0.5),
                   color=color.rgb(50, 140, 70))

# ---------- Camera ----------
EditorCamera(active=False)
Camera.position = (0, 24, 20)
Camera.rotation = (48, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.gold)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.4, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin=(0, 0.5),
                      scale=3, color=color.red)
title_text = Text(text='SNAKE 3D', position=(0, 0.45), origin=(0, 0.5),
                  scale=2.5, color=color.light_blue)

# ---------- Game state ----------
snake = []
direction = Vec3(1, 0, 0)
pending_dir = direction
food = None
score = 0
game_over = False
move_timer = 0.0
speed = BASE_SPEED


def grid_to_world(x, z):
    return Vec3((x - GRID / 2 + 0.5) * CELL_SIZE, 0.5, (z - GRID / 2 + 0.5) * CELL_SIZE)


def random_free_cell():
    occupied = {(s.x, s.z) for s in snake}
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        return None
    return random.choice(free)


def spawn_food():
    global food
    cell = random_free_cell()
    if cell is None:
        end_game('YOU WIN!')
        return
    x, z = cell
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red,
                  position=grid_to_world(x, z))
    food.animation_anim = None


def add_snake_segment(x, z):
    seg = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.rgb(80, 220, 80),
                 position=grid_to_world(x, z))
    snake.append(seg)


def reset_game():
    global snake, direction, pending_dir, food, score, game_over, move_timer, speed
    for e in snake:
        destroy(e)
    snake = []
    direction = Vec3(1, 0, 0)
    pending_dir = direction
    score = 0
    speed = BASE_SPEED
    move_timer = 0.0
    game_over = False
    game_over_text.text = ''
    title_text.enabled = True
    start_x, start_z = GRID // 2, GRID // 2
    for dx in (-1, 0, 1):
        add_snake_segment(start_x + dx, start_z)
    spawn_food()
    update_ui()


def update_ui():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {speed:.1f}'


def end_game(msg):
    global game_over
    game_over = True
    title_text.enabled = False
    game_over_text.text = f'{msg}\nPress R to restart'


def input(key):
    global direction, pending_dir, game_over
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        new_dir = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        new_dir = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        new_dir = Vec3(1, 0, 0)
    if new_dir is not None and not (new_dir == -pending_dir):
        pending_dir = new_dir


def step():
    global score, speed, game_over
    direction_holder[0] = pending_dir
    d = pending_dir
    head = snake[-1]
    nx = round((head.x / CELL_SIZE) + GRID / 2 - 0.5 + d.x)
    nz = round((head.z / CELL_SIZE) + GRID / 2 - 0.5 + d.z)

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game('GAME OVER!')
        return

    # self collision (tail cell will move away unless we grow)
    will_grow = food is not None and Vec3(nx, 0, nz) == Vec3(food.x, 0, food.z)
    body_cells = [(round((s.x / CELL_SIZE) + GRID / 2 - 0.5),
                   round((s.z / CELL_SIZE) + GRID / 2 - 0.5)) for s in snake]
    if not will_grow:
        body_cells = body_cells[:-1]  # tail vacates
    if (nx, nz) in body_cells:
        end_game('GAME OVER!')
        return

    # move snake: add new head, remove tail (if not growing)
    add_snake_segment(nx, nz)
    if will_grow:
        score += 1
        speed += 0.35
        destroy(food)
        food = None
        spawn_food()
        update_ui()
        # head glow
        snake[-1].color = color.rgb(120, 255, 120)
    else:
        old_tail = snake.pop(0)
        destroy(old_tail)
        snake[0].color = color.rgb(80, 220, 80)
        snake[-1].color = color.rgb(120, 255, 120)

    # keep head on top visually
    snake[-1].y = 0.55


direction_holder = [direction]


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    interval = 1.0 / speed
    if move_timer >= interval:
        move_timer = 0
        step()
    # gentle food bob
    if food is not None:
        food.y = 0.5 + sin(time.time() * 4) * 0.15
        food.rotation_y += time.dt * 90


reset_game()
app.run()
