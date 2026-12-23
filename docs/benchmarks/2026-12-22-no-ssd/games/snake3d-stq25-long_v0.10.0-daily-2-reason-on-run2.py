from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 24, 32)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -17)
camera.rotation = (52, 0, 0)

# floor
Entity(model='plane', scale=GRID, color=color.dark_gray, y=0)

def cell_pos(x, z):
    return Vec3((x - GRID / 2 + 0.5) * CELL, 0.5, (z - GRID / 2 + 0.5) * CELL)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
speed_text = Text(text='Speed: 1.0', position=(-0.85, 0.38), scale=1.2, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.orange, anchor_center=True)
hint_text = Text(text='Arrows / WASD to steer   |   R restart   |   ESC quit',
                 position=(0, -0.45), scale=1.0, color=color.gray, anchor_center=True)

snake = []            # list of (x, z); head is snake[0]
body_entities = []
food = None
food_cell = None
direction = (1, 0)    # (dx, dz)
pending_dir = None
alive = True
score = 0
move_interval = 0.25
move_timer = 0.0
MIN_INTERVAL = 0.08

def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        game_over('YOU WIN!')
        return
    food_cell = random.choice(free)
    if food:
        food.destroy()
    food = Entity(model='cube', color=color.red, scale=CELL * 0.8,
                  position=cell_pos(*food_cell), rotation_y=45)

def new_snake():
    global body_entities
    for e in body_entities:
        e.destroy()
    body_entities.clear()
    snake.clear()
    snake.extend([(10, 10), (9, 10), (8, 10)])
    for i, (x, z) in enumerate(snake):
        col = color.lime if i == 0 else color.green
        body_entities.append(Entity(model='cube', color=col, scale=CELL * 0.9,
                                    position=cell_pos(x, z)))

def game_over(message='GAME OVER'):
    global alive
    alive = False
    game_over_text.text = message + '\nPress R to restart'

def restart():
    global score, move_interval, move_timer, direction, pending_dir, alive
    score = 0
    move_interval = 0.25
    move_timer = 0.0
    direction = (1, 0)
    pending_dir = None
    alive = True
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0'
    new_snake()
    spawn_food()

def try_dir(dx, dz):
    global pending_dir
    if (dx, dz) == (-direction[0], -direction[1]):
        return  # no reversing into yourself
    pending_dir = (dx, dz)

def step():
    global direction, pending_dir, alive, score, move_interval
    if pending_dir:
        direction = pending_dir
        pending_dir = None

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    eating = (nx, nz) == food_cell

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return

    # self collision (tail cell is fine to move into if not eating)
    cells = snake if eating else snake[:-1]
    if (nx, nz) in cells:
        game_over()
        return

    snake.insert(0, (nx, nz))
    e = Entity(model='cube', color=color.lime, scale=CELL * 0.9, position=cell_pos(nx, nz))
    body_entities.insert(0, e)
    if len(body_entities) > 1:
        body_entities[1].color = color.green

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_INTERVAL, move_interval * 0.95)
        speed_text.text = f'Speed: {0.25 / move_interval:.1f}'
        spawn_food()
    else:
        tail = snake.pop()
        if body_entities:
            body_entities.pop().destroy()

    for i, (x, z) in enumerate(snake):
        body_entities[i].position = cell_pos(x, z)

def update():
    global move_timer
    if held_keys['escape']:
        application.quit()

    if alive:
        if held_keys['up arrow'] or held_keys['w']:
            try_dir(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            try_dir(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            try_dir(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            try_dir(1, 0)

        move_timer += time.dt
        if move_timer >= move_interval:
            move_timer = 0.0
            step()
    else:
        if held_keys['r']:
            restart()

    if food:
        food.rotation_y += time.dt * 90

restart()
app.run()
