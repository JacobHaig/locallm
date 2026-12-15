from ursina import *
import random
import math

# ----------------- constants -----------------
GRID = 20                 # 20x20 board
OFF = (GRID - 1) / 2      # board center offset so world center is (0,0)

HEAD_COLOR = color.hex('#9ccc65')
BODY_COLOR = color.hex('#388e3c')
FOOD_COLOR = color.hex('#ff1744')
WALL_COLOR = color.hex('#8d6e63')


def to_world(cell):
    x, z = cell
    return Vec3(x - OFF, 0.5, z - OFF)


# ----------------- app / scene -----------------
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background.color = color.rgb(20, 22, 35)

camera.position = (0, 24, 18)
camera.rotation = (53, 0, 0)
camera.fov = 55

# disable ursina's default first-person camera controls
camera.player_controlled = False
if getattr(camera, 'player', None) is not None:
    camera.player = None

# floor
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.hex('#2d6a2d'))

# grid lines
line_color = color.rgba(255, 255, 255, 25)
for i in range(GRID + 1):
    t = i - GRID / 2
    Entity(model=Line([(t, 0.02, -GRID / 2), (t, 0.02, GRID / 2)], thickness=1, color=line_color))
    Entity(model=Line([(-GRID / 2, 0.02, t), (GRID / 2, 0.02, t)], thickness=1, color=line_color))


def wall(pos, scale):
    return Entity(model='cube', position=pos, scale=scale, color=WALL_COLOR)


wall((0, 0.5, -(GRID / 2 + 0.5)), (GRID + 2, 1, 1))
wall((0, 0.5, (GRID / 2 + 0.5)), (GRID + 2, 1, 1))
wall((-(GRID / 2 + 0.5), 0.5, 0), (1, 1, GRID + 2))
wall(((GRID / 2 + 0.5), 0.5, 0), (1, 1, GRID + 2))

# ----------------- UI -----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
info_text = Text(text='WASD / Arrow keys to steer  |  R to restart',
                 position=(-0.85, -0.45), scale=1.0, color=color.rgba(255, 255, 255, 170))
gameover_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), origin=(0, 0),
                     scale=2.4, color=color.hex('#ff5252'), enabled=False)

# ----------------- game state -----------------
snake = []
segments = []
direction = (1, 0)
pending_dir = (1, 0)
food = None
food_pos = None
score = 0
alive = True
move_timer = 0.0


def make_segment(cell):
    return Entity(model='cube', scale=0.9, color=BODY_COLOR, position=to_world(cell))


def refresh_segments():
    for i, (e, cell) in enumerate(zip(segments, snake)):
        e.position = to_world(cell)
        e.color = HEAD_COLOR if i == 0 else BODY_COLOR
        e.scale = 1.0 if i == 0 else 0.9


def spawn_food():
    global food, food_pos, alive
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if food:
        destroy(food)
        food = None
    if not free:
        # board completely filled - player wins
        alive = False
        gameover_text.text = 'YOU WIN!\nPress R to restart'
        gameover_text.enabled = True
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=FOOD_COLOR, position=to_world(food_pos))


def reset():
    global snake, segments, direction, pending_dir, food, food_pos, score, alive, move_timer
    for e in segments:
        destroy(e)
    segments = []
    if food:
        destroy(food)
        food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    alive = True
    move_timer = 0.0
    score_text.text = 'Score: 0'
    gameover_text.text = 'GAME OVER\nPress R to restart'
    gameover_text.enabled = False
    for cell in snake:
        segments.append(make_segment(cell))
    refresh_segments()
    spawn_food()


def die():
    global alive
    alive = False
    if segments:
        segments[0].color = color.red
    gameover_text.enabled = True


def try_turn(dx, dz):
    global pending_dir
    if (dx, dz) == (-direction[0], -direction[1]):
        return  # ignore reversing into yourself
    pending_dir = (dx, dz)


def step():
    global direction, snake, score, alive
    direction = pending_dir
    hx, hz = snake[0]
    new_head = (hx + direction[0], hz + direction[1])
    nx, nz = new_head

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        die()
        return
    # self collision
    if new_head in snake:
        die()
        return

    snake.insert(0, new_head)

    if new_head == food_pos:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        segments.append(make_segment(new_head))  # grow by one
        spawn_food()
    else:
        snake.pop()

    refresh_segments()


# ----------------- main loop -----------------
def update():
    global move_timer

    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + math.sin(time.real_time * 5) * 0.1

    if not alive:
        if held_keys['r']:
            reset()
        return

    # steering: arrow keys and WASD
    if held_keys['up'] or held_keys['w']:
        try_turn(0, -1)
    elif held_keys['down'] or held_keys['s']:
        try_turn(0, 1)
    elif held_keys['left'] or held_keys['a']:
        try_turn(-1, 0)
    elif held_keys['right'] or held_keys['d']:
        try_turn(1, 0)

    # step-by-step movement with gradually increasing speed
    move_timer += time.dt
    interval = max(0.06, 0.18 - score * 0.006)
    while move_timer >= interval and alive:
        move_timer -= interval
        step()


reset()
app.run()
