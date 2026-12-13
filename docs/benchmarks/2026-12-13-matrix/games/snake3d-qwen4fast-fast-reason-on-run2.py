from ursina import *
import random
import math

GRID = 20
HALF = GRID // 2

app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False
window.title = '3D Snake'

# ---------- Camera ----------
camera.position = (0, 22, -18)
camera.rotation_x = 52

# ---------- Board ----------
board = Entity(model='plane', scale=(GRID, GRID), texture='grid',
               texture_scale=(GRID, GRID), color=color.rgb(46, 139, 87),
               double_sided=True)

# ---------- Walls ----------
for x, z, sx, sz in [(0, -HALF, GRID + 1, 0.5), (0, HALF, GRID + 1, 0.5),
                     (-HALF, 0, 0.5, GRID + 1), (HALF, 0, 0.5, GRID + 1)]:
    Entity(model='cube', position=(x, 0.5, z), scale=(sx, 1, sz),
           color=color.dark_gray, collider='box')

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
controls_text = Text(text='Arrows / WASD to move\nR to restart',
                     position=(-0.85, -0.42), scale=1.2, color=color.white)
gameover_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                     position=(0, 0), scale=3, color=color.red, enabled=False)

# ---------- Game state ----------
snake = []
cells = []
direction = Vec3(0, 0, 1)
pending_dir = Vec3(0, 0, 1)
food = None
food_cell = (0, 0)
score = 0
game_over = False
step_timer = 0.0
base_interval = 0.25


def cell_pos(cx, cz):
    return (cx + 0.5, 0.5, cz + 0.5)


def spawn_food():
    global food, food_cell
    occupied = set(cells)
    free = [(x, z) for x in range(-HALF, HALF) for z in range(-HALF, HALF)
            if (x, z) not in occupied]
    if not free:
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=cell_pos(*food_cell),
                  color=color.red)


def reset():
    global snake, cells, direction, pending_dir, score, game_over, food, step_timer
    for e in snake:
        destroy(e)
    if food:
        destroy(food)
    snake = []
    cells = [(0, 0), (0, -1), (0, -2)]
    for i, c in enumerate(cells):
        e = Entity(model='cube', scale=0.9, position=cell_pos(*c),
                   color=color.lime if i == 0 else color.green)
        snake.append(e)
    direction = Vec3(0, 0, 1)
    pending_dir = Vec3(0, 0, 1)
    score = 0
    game_over = False
    step_timer = 0.0
    gameover_text.enabled = False
    score_text.text = 'Score: 0'
    spawn_food()


def die():
    global game_over
    game_over = True
    gameover_text.enabled = True


def try_turn(d):
    global pending_dir
    if d != -direction:
        pending_dir = d


def step():
    global direction, pending_dir, score, food
    direction = pending_dir
    hx, hz = cells[0]
    nx, nz = hx + int(direction.x), hz + int(direction.z)

    # wall collision
    if not (-HALF <= nx < HALF and -HALF <= nz < HALF):
        die()
        return

    eating = (nx, nz) == food_cell
    body = cells if eating else cells[:-1]

    # self collision
    if (nx, nz) in body:
        die()
        return

    cells.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        spawn_food()
    else:
        cells.pop()

    # sync entities
    while len(snake) < len(cells):
        snake.append(Entity(model='cube', scale=0.9, color=color.green))
    while len(snake) > len(cells):
        destroy(snake.pop())
    for e, c in zip(snake, cells):
        e.position = cell_pos(*c)
    snake[0].color = color.lime


def update():
    global step_timer

    if game_over:
        if held_keys['r']:
            reset()
        return

    if held_keys['up arrow'] or held_keys['w']:
        try_turn(Vec3(0, 0, 1))
    if held_keys['down arrow'] or held_keys['s']:
        try_turn(Vec3(0, 0, -1))
    if held_keys['left arrow'] or held_keys['a']:
        try_turn(Vec3(-1, 0, 0))
    if held_keys['right arrow'] or held_keys['d']:
        try_turn(Vec3(1, 0, 0))

    # animate food
    if food:
        food.rotation_y += time.dt * 90
        food.y = 0.5 + 0.15 * math.sin(time.time() * 4)

    # speed increases with score
    interval = max(0.08, base_interval - score * 0.01)
    step_timer += time.dt
    if step_timer >= interval:
        step_timer = 0.0
        step()


reset()
app.run()
