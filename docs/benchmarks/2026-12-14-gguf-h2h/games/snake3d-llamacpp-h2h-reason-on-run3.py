from ursina import *
import random

GRID = 20

DIRS = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
editor_camera.disable()

# ---------- Board ----------
def make_checkerboard():
    from PIL import Image
    s = 16
    img = Image.new('RGB', (s * 2, s * 2))
    for y in range(s * 2):
        for x in range(s * 2):
            img.putpixel((x, y), (58, 62, 72) if (x // s + y // s) % 2 == 0 else (44, 47, 56))
    return Texture(PillowTexture(img))

floor = Entity(model='plane', scale=(GRID, 1, GRID),
               texture=make_checkerboard(), texture_scale=(GRID, GRID), y=0)

wall_mat = color.rgb(90, 100, 130)
Entity(model='cube', scale=(GRID + 2, 1, 1), origin_y=0.5,
       position=(0, 0, GRID / 2 + 0.5), color=wall_mat)
Entity(model='cube', scale=(GRID + 2, 1, 1), origin_y=0.5,
       position=(0, 0, -GRID / 2 - 0.5), color=wall_mat)
Entity(model='cube', scale=(1, 1, GRID), origin_y=0.5,
       position=(GRID / 2 + 0.5, 0, 0), color=wall_mat)
Entity(model='cube', scale=(1, 1, GRID), origin_y=0.5,
       position=(-GRID / 2 - 0.5, 0, 0), color=wall_mat)

camera.position = (0, 21, 16)
camera.rotation_x = 55

# ---------- HUD ----------
score_text = Text('', position=(-0.85, 0.45), scale=2, color=color.white)
over_text = Text('', position=(0, 0.05), origin=(0, 0), scale=3,
                 color=color.red, visible=False)
hint_text = Text('Arrows / WASD to steer', position=(-0.85, -0.45),
                 scale=1.5, color=color.gray)

# ---------- Game state ----------
def world_pos(col, row):
    return Vec3(col - GRID / 2 + 0.5, 0.45, row - GRID / 2 + 0.5)

snake = []
snake_ents = []
food = None
food_pos = None
score = 0
cur_dir = (1, 0)
pending_dir = None
step_timer = 0.0
step_time = 0.2
state = 'play'

def make_segment_entity(head=False):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               color=color.lime if head else color.green,
               texture='white_cube')
    return e

def spawn_food():
    global food_pos
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in snake]
    if not free:
        game_over('YOU WIN!')
        return
    food_pos = random.choice(free)
    food.position = world_pos(*food_pos)

def rebuild_segments():
    # keep entity count in sync with snake length
    while len(snake_ents) < len(snake):
        snake_ents.append(make_segment_entity(head=False))
    for i, e in enumerate(snake_ents):
        e.enabled = i < len(snake)
        e.color = color.lime if i == 0 else color.green
        e.position = world_pos(*snake[i])

def restart():
    global snake, snake_ents, score, cur_dir, pending_dir
    global step_timer, step_time, state
    for e in snake_ents:
        destroy(e)
    snake_ents.clear()
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    score = 0
    cur_dir = (1, 0)
    pending_dir = None
    step_timer = 0.0
    step_time = 0.2
    state = 'play'
    over_text.visible = False
    score_text.text = 'Score: 0'
    spawn_food()
    rebuild_segments()

def game_over(msg):
    global state
    state = 'over'
    over_text.text = msg + '\n\nPress R to restart'
    over_text.visible = True

def do_step():
    global snake, cur_dir, pending_dir, score, step_time, state, step_timer

    if pending_dir is not None:
        if not (pending_dir[0] == -cur_dir[0] and pending_dir[1] == -cur_dir[1]):
            cur_dir = pending_dir
        pending_dir = None

    hc, hr = snake[0]
    nc, nr = hc + cur_dir[0], hr + cur_dir[1]

    # wall collision
    if nc < 0 or nc >= GRID or nr < 0 or nr >= GRID:
        game_over('GAME OVER - hit the wall!')
        return

    eating = (nc == food_pos and food_pos is not None)
    body = snake if eating else snake[:-1]
    if (nc, nr) in body:
        game_over('GAME OVER - hit yourself!')
        return

    snake.insert(0, (nc, nr))
    if eating:
        score += 1
        step_time = max(0.055, 0.2 - score * 0.004)
        spawn_food()
        if state != 'play':
            snake.pop(0)
            return
    else:
        snake.pop()

    rebuild_segments()
    score_text.text = f'Score: {score}'

# ---------- Food ----------
food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
              color=color.orange, texture='white_cube')

# ---------- Input ----------
def input(key):
    global pending_dir, state
    if key in DIRS:
        d = DIRS[key]
        ref = pending_dir if pending_dir is not None else cur_dir
        if d != (-ref[0], -ref[1]):
            pending_dir = d
    elif key == 'r' and state == 'over':
        restart()
    elif key == 'escape':
        application.quit()

# ---------- Main loop ----------
def update():
    global step_timer
    if food is not None:
        food.rotation_y += time.dt * 120
        food.y = 0.45 + math.sin(time.time() * 4) * 0.12
    if state == 'play':
        step_timer += time.dt
        if step_timer >= step_time:
            step_timer = 0.0
            do_step()

restart()
app.run()
