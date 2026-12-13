from ursina import *
import random
from math import degrees, atan2

GRID = 20
BASE_SPEED = 0.28          # seconds per step at score 0
MIN_SPEED = 0.07           # fastest step interval

app = Ursina(title='3D Snake', window_size=(1000, 800),
             development_panel=False, vsync=False)
scene.background = color.rgb(25, 25, 40)

# ---------- board ----------
Entity(model='plane', scale=(GRID, 1, GRID), position=(GRID / 2, 0, GRID / 2),
       color=color.rgb(45, 80, 45))

wall_color = color.rgb(90, 90, 105)
def make_wall(pos, scale):
    Entity(model='cube', position=pos, scale=scale, color=wall_color,
           collider='box')

make_wall((GRID / 2, 0.5, -0.5),   (GRID + 2, 1, 1))
make_wall((GRID / 2, 0.5, GRID + 0.5), (GRID + 2, 1, 1))
make_wall((-0.5, 0.5, GRID / 2),   (1, 1, GRID))
make_wall((GRID + 0.5, 0.5, GRID / 2), (1, 1, GRID))

# ---------- camera ----------
camera.position = (GRID / 2, 22, -10)
camera.rotation = (degrees(atan2(22, GRID / 2 + 10)), 0, 0)

# ---------- HUD ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45),
                  scale=1.6, color=color.white)
msg_text = Text(text='', origin=(0, 0), position=(0, 0),
                scale=2.2, color=color.yellow)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.87, -0.46), scale=1.0, color=color.gray)

# ---------- food ----------
food = Entity(model='cube', scale=0.85, color=color.red)

# ---------- game state ----------
snake = []
meshes = []
direction = (0, 1)
food_cell = None
score = 0
game_over = False
timer = 0.0

def world_pos(cell):
    return Vec3(cell[0] + 0.5, 0.5, cell[1] + 0.5)

def make_segment():
    return Entity(model='cube', scale=0.9)

def spawn_food():
    global food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        end_game(True)
        return
    food_cell = random.choice(free)
    food.position = world_pos(food_cell)

def try_dir(d):
    # ignore direct reversal
    if (d[0] != -direction[0] or d[1] != -direction[1]):
        direction = d

def end_game(won=False):
    global game_over
    game_over = True
    msg_text.text = 'YOU WIN!\n\nPress R to restart' if won \
                    else 'GAME OVER\n\nPress R to restart'

def restart():
    global snake, meshes, direction, score, game_over, timer, food_cell
    for m in meshes:
        destroy(m)
    meshes = []
    snake = [(10, 10), (10, 9), (10, 8)]
    direction = (0, 1)
    score = 0
    game_over = False
    timer = 0.0
    msg_text.text = ''
    score_text.text = 'Score: 0'
    for _ in snake:
        e = make_segment()
        e.color = color.green
        meshes.append(e)
    for i, cell in enumerate(snake):
        meshes[i].position = world_pos(cell)
    meshes[0].color = color.lime
    spawn_food()

def current_speed():
    return max(MIN_SPEED, BASE_SPEED - score * 0.006)

def step():
    global snake, direction, score, food_cell
    head = snake[0]
    nx, nz = head[0] + direction[0], head[1] + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game(False)
        return

    eating = ((nx, nz) == food_cell)

    # self collision (tail cell frees up if not eating)
    body = set(snake) if eating else set(snake[:-1])
    if (nx, nz) in body:
        end_game(False)
        return

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
        meshes.append(make_segment())
        meshes[-1].color = color.green
    else:
        snake.pop()

    for i, cell in enumerate(snake):
        meshes[i].position = world_pos(cell)
    meshes[0].color = color.lime

def update():
    # food animation
    food.rotation_y += time.dt * 120
    food.y = 0.5 + 0.15 * sin(time.real_time * 4)

    if held_keys['r'] and game_over:
        restart()
        return

    if game_over:
        return

    if held_keys['up arrow'] or held_keys['w']:
        try_dir((0, 1))
    elif held_keys['down arrow'] or held_keys['s']:
        try_dir((0, -1))
    elif held_keys['right arrow'] or held_keys['d']:
        try_dir((1, 0))
    elif held_keys['left arrow'] or held_keys['a']:
        try_dir(-1, 0) if False else try_dir((-1, 0))

    timer += time.dt
    if timer >= current_speed():
        timer = 0.0
        step()

restart()
app.run()
