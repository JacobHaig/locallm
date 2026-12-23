from ursina import *
import random
import math

# ------------------------------------------------------------------ #
#  Settings
# ------------------------------------------------------------------ #
GRID = 20                     # 20 x 20 board
OFFSET = (GRID - 1) / 2       # centers the grid on the origin
BASE_INTERVAL = 0.22          # seconds per step at the start
MIN_INTERVAL = 0.07           # fastest allowed step
SPEED_STEP = 0.006            # how much faster per apple

DIRS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
KEYMAP = {
    'up arrow': 'up',   'w': 'up',
    'down arrow': 'down', 's': 'down',
    'left arrow': 'left', 'a': 'left',
    'right arrow': 'right', 'd': 'right',
}

# ------------------------------------------------------------------ #
#  App / scene
# ------------------------------------------------------------------ #
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 20, -18)
camera.fov = 70
camera.look_at(Vec3(0, 0, 0))

Entity(directional_light=True, rotation=(55, -30, 0))

# board -----------------------------------------------------------
Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.2,
       color=color.rgb(44, 74, 52), collider=None)

line_color = color.rgb(70, 108, 80)
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.01, 0),
           color=line_color, collider=None)
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.01, p),
           color=line_color, collider=None)

# walls -----------------------------------------------------------
WALL_H = 1.0
wall_color = color.rgba(220, 70, 70, 130)
Entity(model='cube', scale=(GRID + 0.6, WALL_H, 0.3),
       position=(0, WALL_H / 2, -GRID / 2 - 0.15), color=wall_color, collider=None)
Entity(model='cube', scale=(GRID + 0.6, WALL_H, 0.3),
       position=(0, WALL_H / 2, GRID / 2 + 0.15), color=wall_color, collider=None)
Entity(model='cube', scale=(0.3, WALL_H, GRID + 0.6),
       position=(-GRID / 2 - 0.15, WALL_H / 2, 0), color=wall_color, collider=None)
Entity(model='cube', scale=(0.3, WALL_H, GRID + 0.6),
       position=(GRID / 2 + 0.15, WALL_H / 2, 0), color=wall_color, collider=None)

# food ------------------------------------------------------------
food = Entity(model='cube', scale=0.85, color=color.rgb(255, 190, 40), collider=None)

# UI --------------------------------------------------------------
score_text = Text(text='SCORE: 0', position=(-0.85, 0.44), scale=1.6,
                  color=color.white)
hint_text = Text(text='Arrows / WASD steer   -   R restart   -   ESC quit',
                 origin=(0, 0), position=(0, -0.45), scale=1.0, color=color.gray)
game_over_text = Text(text='', origin=(0, 0), scale=2.4,
                      color=color.rgb(255, 90, 90), enabled=False)

# ------------------------------------------------------------------ #
#  Game state
# ------------------------------------------------------------------ #
snake = []
meshes = []
food_pos = (0, 0)
current_dir = 'right'
pending_dir = None
score = 0
game_over = False
move_timer = 0.0
move_interval = BASE_INTERVAL


def world_pos(coords):
    x, y = coords
    return (x - OFFSET, 0.5, y - OFFSET)


def make_segment(coords, index):
    if index == 0:
        col = color.rgb(130, 255, 150)
        size = 0.96
    else:
        col = color.rgb(60, 200, 115) if index % 2 else color.rgb(35, 165, 90)
        size = 0.9
    return Entity(model='cube', scale=size, color=col,
                  position=world_pos(coords), collider=None)


def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in snake]
    if not free:
        end_game('YOU WIN!')
        return
    food_pos = random.choice(free)
    food.position = world_pos(food_pos)


def new_game():
    global snake, meshes, current_dir, pending_dir
    global score, game_over, move_interval, move_timer
    for m in meshes:
        destroy(m)
    cx, cy = GRID // 2, GRID // 2
    snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
    meshes = [make_segment(c, i) for i, c in enumerate(snake)]
    current_dir = 'right'
    pending_dir = None
    score = 0
    game_over = False
    move_interval = BASE_INTERVAL
    move_timer = 0.0
    score_text.text = 'SCORE: 0    SPEED: 1.0x'
    game_over_text.enabled = False
    spawn_food()


def end_game(message):
    global game_over
    game_over = True
    game_over_text.text = message + '\n\nPress  R  to restart'
    game_over_text.enabled = True


def turn(new_dir):
    global pending_dir
    if pending_dir is not None:
        return                       # one turn per step
    if new_dir == current_dir or new_dir == OPPOSITE[current_dir]:
        return
    pending_dir = new_dir


def step():
    global snake, meshes, current_dir, pending_dir, score, move_interval
    if pending_dir is not None:
        current_dir = pending_dir
        pending_dir = None

    dx, dy = DIRS[current_dir]
    hx, hy = snake[0]
    nx, ny = hx + dx, hy + dy

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game('CRASHED INTO THE WALL!')
        return

    eating = (nx, ny) == food_pos
    blocked = snake if eating else snake[:-1]
    if (nx, ny) in blocked:
        end_game('YOU BIT YOURSELF!')
        return

    snake.insert(0, (nx, ny))
    meshes.insert(0, make_segment((nx, ny), 0))

    if eating:
        score += 1
        move_interval = max(MIN_INTERVAL, BASE_INTERVAL - score * SPEED_STEP)
        score_text.text = 'SCORE: {}    SPEED: {:.1f}x'.format(
            score, BASE_INTERVAL / move_interval)
        spawn_food()
    else:
        snake.pop()
        destroy(meshes.pop())


# ------------------------------------------------------------------ #
#  Input / loop
# ------------------------------------------------------------------ #
def input(key):
    if key == 'escape':
        application.quit()
        return
    if key == 'r':
        new_game()
        return
    if game_over:
        return
    direction = KEYMAP.get(key)
    if direction:
        turn(direction)


def update():
    global move_timer
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        step()

    food.rotation_y += 130 * time.dt
    food.rotation_x += 70 * time.dt
    food.y = 0.55 + math.sin(time.real_time() * 3.0) * 0.18


new_game()
app.run()
