from ursina import *
import random
import time

GRID = 20
OFF = (GRID - 1) / 2.0

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle from the +z side
camera.position = (0, 22, 16)
camera.rotation_x = -54

# Board
floor = Cube(scale=(GRID, 0.5, GRID), position=(0, -0.75, 0), color=color.dark_gray)
wall_color = color.gray
add_wall = None
def make_wall(x, z, sx, sz):
    return Cube(scale=(sx, 1.0, sz), position=(x, -0.2, z), color=wall_color)
make_wall(0, -(OFF + 1), GRID + 2, 1)
make_wall(0, (OFF + 1), GRID + 2, 1)
make_wall(-(OFF + 1), 0, 1, GRID + 2)
make_wall((OFF + 1), 0, 1, GRID + 2)

# Food
food_pos = (0, 0)
food = Cube(scale=0.9, color=color.red, position=(0, 0, 0))

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.39), scale=1.0, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0), scale=2.2, color=color.red, enabled=False)

# Game state
snake_pos = []
segments = []
direction = (0, -1)
score = 0
alive = True
last_step = 0.0


def world(pos):
    return Vec3(pos[0] - OFF, 0, pos[1] - OFF)


def spawn_food():
    global food_pos
    occupied = set(snake_pos)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game('YOU WIN! Press R to play again')
        return
    food_pos = random.choice(free)
    food.position = world(food_pos)


def reset():
    global snake_pos, segments, direction, score, alive, last_step
    for s in segments:
        destroy(s)
    segments = []
    snake_pos = [(10, 10), (10, 11), (10, 12)]
    for i, p in enumerate(snake_pos):
        c = Cube(position=world(p), color=color.green if i == 0 else color.lime, scale=0.95)
        segments.append(c)
    direction = (0, -1)
    score = 0
    alive = True
    game_over_text.enabled = False
    update_ui()
    spawn_food()
    last_step = time.time()


def update_ui():
    score_text.text = f'Score: {score}'
    interval = step_interval()
    speed_text.text = f'Speed: {0.16 / interval:.1f}x'


def step_interval():
    return max(0.06, 0.16 - score * 0.004)


def end_game(msg='GAME OVER  -  press R to restart'):
    global alive
    alive = False
    game_over_text.text = msg + f'\nScore: {score}'
    game_over_text.enabled = True
    food.color = color.dark_gray


def input_dir():
    if held_keys['up arrow'] or held_keys['w']:
        return (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        return (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        return (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        return (1, 0)
    return None


def step():
    global direction, score, alive
    hx, hz = snake_pos[0]
    nh = (hx + direction[0], hz + direction[1])

    # Wall collision
    if nh[0] < 0 or nh[0] >= GRID or nh[1] < 0 or nh[1] >= GRID:
        end_game('CRASHED INTO THE WALL!  -  press R to restart')
        return

    ate = (nh == food_pos)

    # Self collision (tail cell frees up when not eating)
    body = snake_pos if ate else snake_pos[:-1]
    if nh in body:
        end_game('ATE YOURSELF!  -  press R to restart')
        return

    # Grow: add new head segment
    head_cube = Cube(position=world(nh), color=color.green, scale=0.95)
    segments.insert(0, head_cube)
    segments[1].color = color.lime
    snake_pos.insert(0, nh)

    if ate:
        score += 1
        update_ui()
        spawn_food()
    else:
        tail = snake_pos.pop()
        destroy(segments.pop())
        segments[0].color = color.green


def update():
    global direction, last_step
    if held_keys['r']:
        reset()
        return
    if not alive:
        return

    d = input_dir()
    if d is not None:
        opposite = (-direction[0], -direction[1])
        if d != opposite:
            direction = d

    now = time.time()
    if now - last_step >= step_interval():
        last_step = now
        step()


reset()
app.run()
