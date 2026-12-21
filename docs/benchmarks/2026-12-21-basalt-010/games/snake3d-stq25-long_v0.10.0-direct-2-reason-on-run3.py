from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# ---------- scene ----------
ground = Cube(model='Cube', texture=None, scale=(GRID + 2, 0.2, GRID + 2),
              position=(0, -0.1, 0), color=color.hex('#2d6a4f'))

for wall, pos, scale in [
    (Cube, (0, 0.3, -GRID / 2 - 0.6), (GRID + 2.4, 0.8, 0.4)),
    (Cube, (0, 0.3,  GRID / 2 + 0.6), (GRID + 2.4, 0.8, 0.4)),
    (Cube, (-GRID / 2 - 0.6, 0.3, 0), (0.4, 0.8, GRID + 2.4)),
    (Cube, ( GRID / 2 + 0.6, 0.3, 0), (0.4, 0.8, GRID + 2.4)),
]:
    wall(model='Cube', texture=None, position=pos, scale=scale, color=color.hex('#b08968'))

DirectionalLight(direction=Vec3(0.3, -1, 0.4))
scene.ambient_light = color.rgb(90, 90, 90)

camera.position = Vec3(0, 18, -15)
camera.rotation_x = 52

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
over_text = Text(text='', position=(0, 0), anchor_center=True, scale=2, color=color.red)

# ---------- state ----------
segments = []
snake = []            # list of (x, z) grid cells, head first
direction = Vec3(1, 0, 0)
pending_dir = None
food = None
food_cell = None
score = 0
game_over = False
move_timer = 0.0

def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

def move_interval():
    return max(0.07, 0.22 - score * 0.006)

def add_segment(x, z):
    seg = Cube(model='Cube', texture=None, scale=0.9,
               position=cell_pos(x, z), color=color.green)
    segments.append(seg)

def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if food:
        food.destroy()
    if not free:
        end_game('YOU WIN!')
        return
    food_cell = random.choice(free)
    food = Cube(model='Cube', texture=None, scale=0.8,
                position=cell_pos(*food_cell), color=color.red)

def end_game(msg):
    global game_over
    game_over = True
    over_text.text = msg + '\nPress R to restart'

def reset():
    global segments, snake, direction, pending_dir, food, food_cell
    global score, game_over, move_timer
    for s in segments:
        s.destroy()
    if food:
        food.destroy()
    segments = []
    snake = []
    direction = Vec3(1, 0, 0)
    pending_dir = None
    score = 0
    game_over = False
    move_timer = 0.0
    over_text.text = ''
    score_text.text = 'Score: 0'
    start = GRID // 2
    for i in range(3):
        snake.append((start - i, start))
    for cell in snake:
        add_segment(*cell)
    spawn_food()

def try_dir(d):
    global pending_dir
    if pending_dir is None and (d + direction) != Vec3(0, 0, 0):
        pending_dir = d

def step():
    global score, game_over
    if pending_dir is not None:
        direction = pending_dir
        pending_dir = None
    hx, hz = snake[0]
    nx, nz = hx + int(direction.x), hz + int(direction.z)
    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake:
        end_game('GAME OVER')
        return
    snake.insert(0, (nx, nz))
    add_segment(nx, nz)
    if (nx, nz) == food_cell:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
        segments.pop().destroy()

def update():
    global move_timer
    if game_over:
        if held_keys['r']:
            reset()
        return
    if held_keys['left arrow'] or held_keys['a']:
        try_dir(Vec3(-1, 0, 0))
    if held_keys['right arrow'] or held_keys['d']:
        try_dir(Vec3(1, 0, 0))
    if held_keys['up arrow'] or held_keys['w']:
        try_dir(Vec3(0, 0, 1))
    if held_keys['down arrow'] or held_keys['s']:
        try_dir(Vec3(0, 0, -1))
    move_timer += time.dt
    if move_timer >= move_interval():
        move_timer = 0.0
        step()

reset()
app.run()
