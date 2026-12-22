from ursina import *
import random
from PIL import Image

GRID = 20

# ---------- checkerboard texture ----------
def make_checker(path, n, c1, c2):
    img = Image.new('RGBA', (n, n))
    px = img.load()
    for y in range(n):
        for x in range(n):
            px[x, y] = c1 if (x + y) % 2 == 0 else c2
    img.save(path)

make_checker('snake_checker.png', GRID, (38, 96, 38, 255), (28, 72, 28, 255))

# ---------- app / scene ----------
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(12, 12, 24)

camera.position = (0, 21, 16)
camera.rotation_x = 54
camera.fov = 55

board = Entity(model='plane', scale=(GRID, 1, GRID), texture='snake_checker.png', y=0)

wall_color = color.gray(0.45, 0.6)
wall_data = [
    ((0, 0.5, -GRID / 2 - 0.25), (GRID + 1, 1, 0.5)),
    ((0, 0.5,  GRID / 2 + 0.25), (GRID + 1, 1, 0.5)),
    ((-GRID / 2 - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
    (( GRID / 2 + 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
]
for p, s in wall_data:
    Entity(model='cube', position=p, scale=s, color=wall_color, collider='box')

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer\nR to restart',
                 position=(-0.87, -0.42), scale=1,
                 color=color.rgba(255, 255, 255, 160))
gameover_text = Text(text='', position=(0, 0), origin=(0, 0), scale=4,
                     color=color.orange, enabled=False)

# ---------- game state ----------
direction = Vec2(1, 0)
dir_queue = []
positions = []
body = []
food = None
food_pos = None
score = 0
game_over = False
timer = 0.0

ROT = {Vec2(0, 1): 0, Vec2(0, -1): 180, Vec2(1, 0): 90, Vec2(-1, 0): -90}


def to_world(gx, gz):
    return (gx - (GRID - 1) / 2, 0.5, gz - (GRID - 1) / 2)


def make_head_entity(gx, gz, d):
    e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
               color=color.rgb(190, 255, 90), position=to_world(gx, gz))
    eye1 = Entity(parent=e, model='cube', scale=0.18,
                  color=color.black, pos=(-0.22, 0.25, 0.42))
    eye2 = Entity(parent=e, model='cube', scale=0.18,
                  color=color.black, pos=(0.22, 0.25, 0.42))
    e.rotation_y = ROT.get(d, 0)
    return e


def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in positions]
    if not free:
        win()
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.red,
                      texture='white_cube')
    food.position = to_world(*food_pos)


def win():
    global game_over
    game_over = True
    gameover_text.text = 'YOU WIN!\n\nPress R to restart'
    gameover_text.enabled = True


def die():
    global game_over
    game_over = True
    gameover_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    gameover_text.enabled = True


def step():
    global direction, score, timer
    if dir_queue:
        d = dir_queue.pop(0)
        if d != direction * -1:
            direction = d

    head = positions[0]
    nh = (head[0] + int(direction.x), head[1] + int(direction.y))

    # wall or self collision (tail cell is about to move away)
    if not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID) or nh in positions[:-1]:
        die()
        return

    ate = (nh == food_pos)
    positions.insert(0, nh)

    body.insert(0, make_head_entity(nh[0], nh[1], direction))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        positions.pop()
        body.pop().destroy()


def read_input():
    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = Vec2(0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        d = Vec2(0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        d = Vec2(-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        d = Vec2(1, 0)
    if d is None:
        return
    last = dir_queue[-1] if dir_queue else direction
    if d != last and d != last * -1:
        dir_queue.append(d)


def reset():
    global direction, dir_queue, positions, body, food, food_pos
    global score, game_over, timer

    for e in body:
        e.destroy()
    if food:
        food.destroy()

    direction = Vec2(1, 0)
    dir_queue = []
    positions = [(10, 10), (9, 10), (8, 10)]
    body = [make_head_entity(*positions[0], direction)]
    body.append(Entity(model='cube', scale=(0.95, 0.95, 0.95),
                       color=color.green.darken(0.15), position=to_world(*positions[1])))
    body.append(Entity(model='cube', scale=(0.95, 0.95, 0.95),
                       color=color.green.darken(0.3), position=to_world(*positions[2])))

    score = 0
    score_text.text = f'Score: {score}'
    game_over = False
    gameover_text.enabled = False
    timer = 0.0
    spawn_food()


def update():
    global timer

    if game_over:
        if held_keys['r']:
            reset()
        return

    read_input()

    if food:
        food.rotation_y += 120 * time.dt
        food.y = 0.55 + 0.15 * sin(time.real_time * 4)

    timer += time.dt
    interval = max(0.055, 0.18 - score * 0.004)  # speed increases with score
    if timer >= interval:
        timer = 0.0
        step()


reset()
app.run()
