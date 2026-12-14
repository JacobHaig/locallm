from ursina import *
import random

GRID_SIZE = 20
HALF = (GRID_SIZE - 1) / 2

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

scene.background.color = color(25, 25, 35)

# --- Board ---
Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE), y=0,
       color=color(45, 55, 65))

wall_color = color(100, 110, 130)
thick = 0.5
h = 1.0
w = GRID_SIZE / 2 + thick / 2
for pos, scale in [
    ((0, h / 2,  w), (GRID_SIZE + 2 * thick, h, thick)),
    ((0, h / 2, -w), (GRID_SIZE + 2 * thick, h, thick)),
    (( w, h / 2, 0), (thick, h, GRID_SIZE + 2 * thick)),
    ((-w, h / 2, 0), (thick, h, GRID_SIZE + 2 * thick)),
]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

camera.position = (0, 22, -20)
camera.look_at(Vec3(0, 0, 0))

# --- UI ---
score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, color=color.white)
over_text = Text(text='', position=(0, 0.05), anchor='center', scale=2.2, color=color(255, 90, 90))
over_text.enabled = False

# --- Game state ---
segments = []
positions = []
direction = Vec2(1, 0)
dir_queue = []
food = None
food_pos = None
score = 0
speed = 0.22
game_over = False


def g2w(x, y):
    return Vec3(x - HALF, 0.5, y - HALF)


def add_segment(pos):
    segments.append(Entity(model='cube', scale=0.9, color=color.green,
                           position=g2w(pos[0], pos[1])))
    positions.append(Vec2(pos[0], pos[1]))


def spawn_food():
    global food, food_pos
    occupied = set(positions)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
            if (x, y) not in occupied]
    if not free:
        end_game('YOU WIN!')
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color(255, 80, 80))
    food.position = g2w(food_pos[0], food_pos[1])


def end_game(msg='GAME OVER'):
    global game_over
    game_over = True
    over_text.text = msg + '\nPress R to restart'
    over_text.enabled = True


def reset():
    global direction, dir_queue, score, speed, game_over, food, food_pos
    for s in segments:
        destroy(s)
    segments.clear()
    positions.clear()
    if food is not None:
        destroy(food)
        food = None
    direction = Vec2(1, 0)
    dir_queue = []
    score = 0
    speed = 0.22
    game_over = False
    over_text.enabled = False
    mid = GRID_SIZE // 2
    for i in range(3):
        add_segment((mid - i, mid))
    score_text.text = 'Score: 0'
    spawn_food()
    invoke(step, delay=speed)


def step():
    global direction, food_pos, score, speed
    if game_over:
        return

    if dir_queue:
        nd = dir_queue.pop(0)
        if nd != -direction:
            direction = nd

    new_head = positions[0] + direction
    in_bounds = 0 <= new_head.x < GRID_SIZE and 0 <= new_head.y < GRID_SIZE
    eating = food_pos is not None and new_head == Vec2(food_pos[0], food_pos[1])
    body_to_check = positions if eating else positions[:-1]

    if not in_bounds or new_head in body_to_check:
        end_game()
        return

    positions.insert(0, new_head)
    segments.insert(0, Entity(model='cube', scale=0.9, color=color.green,
                              position=g2w(new_head.x, new_head.y)))

    if eating:
        score += 1
        speed = max(0.08, speed * 0.95)
        food_pos = None
        spawn_food()
    else:
        positions.pop()
        destroy(segments.pop())

    for i, (seg, p) in enumerate(zip(segments, positions)):
        seg.position = g2w(p.x, p.y)
        seg.color = color(120, 240, 120) if i == 0 else color(40, 170, 70)

    score_text.text = f'Score: {score}'
    invoke(step, delay=speed)


def input(key):
    if game_over:
        if key == 'r':
            reset()
        return

    dirs = {
        'up arrow': Vec2(0, 1),  'w': Vec2(0, 1),
        'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
        'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
        'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
    }
    if key in dirs:
        nd = dirs[key]
        last = dir_queue[-1] if dir_queue else direction
        if nd != -last and len(dir_queue) < 3:
            dir_queue.append(nd)


def update():
    if food is not None:
        food.rotation_y += time.dt * 120
        food.rotation_x += time.dt * 60


reset()
app.run()
