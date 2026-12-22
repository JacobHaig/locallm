import random
from ursina import *

GRID = 20
CELL = 1.0
HALF = (GRID - 1) / 2.0


def cpos(gx, gy):
    return Vec3((gx - HALF) * CELL, 0.5, (gy - HALF) * CELL)


app = Ursina()
window.title = '3D Snake'
scene.background_color = color.rgb(24, 26, 38)

camera = Camera(position=(0, 19, 16))
camera.look_at(Vec3(0, 0, 0))

# floor
floor = Entity(model='plane', scale=(GRID, 1, GRID), y=0, color=color.rgb(40, 82, 46))

# subtle grid lines
for i in range(GRID + 1):
    off = (i - GRID / 2.0) * CELL
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(off, 0.01, 0),
           color=color.rgb(55, 105, 60), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.01, off),
           color=color.rgb(55, 105, 60), unlit=True)

# walls
wall_col = color.rgb(90, 70, 50)
edge = GRID / 2.0 + 0.4
Entity(model='cube', scale=(GRID + 1.6, 1.2, 0.8), position=(0, 0.6, -edge), color=wall_col)
Entity(model='cube', scale=(GRID + 1.6, 1.2, 0.8), position=(0, 0.6, edge), color=wall_col)
Entity(model='cube', scale=(0.8, 1.2, GRID + 1.6), position=(-edge, 0.6, 0), color=wall_col)
Entity(model='cube', scale=(0.8, 1.2, GRID + 1.6), position=(edge, 0.6, 0), color=wall_col)

score_text = Text(text='Score: 0', position=(-0.85, 0.44), scale=1.6, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.37), scale=1.1, color=color.rgb(200, 200, 255))
state_text = Text(text='', position=(0, 0), scale=2.2, color=color.rgb(255, 90, 90))

DIRS = {
    'w': (0, -1), 'up arrow': (0, -1),
    's': (0, 1),  'down arrow': (0, 1),
    'a': (-1, 0), 'left arrow': (-1, 0),
    'd': (1, 0),  'right arrow': (1, 0),
}

snake = []
segments = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food_entity = None
score = 0
alive = True
delay = 0.22
base_delay = 0.22
timer = 0.0


def make_segment(gx, gy, col):
    return Entity(model='cube', scale=(CELL * 0.95, CELL * 0.95, CELL * 0.95),
                  position=cpos(gx, gy), color=col)


def spawn_food():
    global food_entity, food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        game_over('YOU WIN!')
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
                         position=cpos(*food_pos), color=color.rgb(230, 60, 60))


def game_over(msg):
    global alive
    alive = False
    state_text.text = msg + '\nPress R to restart'


def init_game():
    global snake, segments, direction, next_direction, score, alive
    global delay, timer, food_entity, food_pos
    for e in segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    segments = [make_segment(*snake[0], color.rgb(120, 230, 120)),
                make_segment(*snake[1], color.rgb(70, 180, 70)),
                make_segment(*snake[2], color.rgb(70, 180, 70))]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    alive = True
    delay = base_delay
    timer = 0.0
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    state_text.text = ''
    spawn_food()


def step():
    global snake, segments, direction, next_direction, score, delay, food_pos
    direction = next_direction
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID or (nx, ny) in snake[:-1]:
        game_over('GAME OVER')
        return

    eating = (nx, ny) == food_pos

    head = make_segment(nx, ny, color.rgb(140, 255, 140))
    segments.insert(0, head)
    snake.insert(0, (nx, ny))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        delay = max(0.07, base_delay - score * 0.006)
        speed_text.text = f'Speed: {round(base_delay / delay, 1)}x'
        spawn_food()
    else:
        tail = segments.pop()
        destroy(tail)
        snake.pop()


def update():
    global timer
    if food_entity:
        food_entity.rotation.y += 90 * time.dt
        food_entity.y = 0.5 + sin(time.time() * 4) * 0.15
    if segments:
        segments[0].rotation.y = lerp(segments[0].rotation.y, 0, time.dt * 5)
    if not alive:
        return
    timer += time.dt
    if timer >= delay:
        timer = 0.0
        step()


def on_key_press(key, modifiers):
    key = key.lower()
    if key == 'r':
        init_game()
        return
    if key in DIRS and alive:
        nd = DIRS[key]
        if (nd[0] + next_direction[0], nd[1] + next_direction[1]) != (0, 0):
            next_direction = nd


init_game()
app.run()
