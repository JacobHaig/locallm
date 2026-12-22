from ursina import *
import random

GRID = 20
HALF = GRID // 2

app = Ursina()
window.title = '3D Snake'
scene.background_color = color.rgb(25, 25, 45)

camera.position = (0, -HALF - 6, HALF + 7)
camera.rotation_x = 50
camera.fov = 60

# Board
Entity(model='plane', scale=(GRID, GRID, 1), color=color.rgb(45, 100, 60))

# Walls
wall_color = color.rgb(130, 130, 150)
Entity(model='cube', position=(0, HALF + 0.25, 0.25), scale=(GRID + 1, 0.5, 0.5), color=wall_color)
Entity(model='cube', position=(0, -HALF - 0.25, 0.25), scale=(GRID + 1, 0.5, 0.5), color=wall_color)
Entity(model='cube', position=(-HALF - 0.25, 0, 0.25), scale=(0.5, GRID + 1, 0.5), color=wall_color)
Entity(model='cube', position=(HALF + 0.25, 0, 0.25), scale=(0.5, GRID + 1, 0.5), color=wall_color)

head_color = color.lime
body_color = color.rgb(60, 180, 70)
food_color = color.rgb(230, 60, 60)

food = Entity(model='cube', scale=0.8, color=food_color)

score_text = Text('', origin=(0, 0), position=(-0.85, 0.45), scale=1.5)
message_text = Text('', origin=(0, 0), scale=2.2)

state = 'playing'
snake = []
snake_entities = []
food_pos = None
direction = (0, 1)
pending = None
score = 0
interval = 0.22
timer = 0.0


def cell_pos(p):
    return Vec3(p[0] - HALF + 0.5, p[1] - HALF + 0.5, 0.5)


def spawn_food():
    global food_pos, state
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        message_text.text = 'YOU WIN!\nPress R to restart'
        state = 'over'
        return
    food_pos = random.choice(free)
    food.position = cell_pos(food_pos)
    food.enabled = True


def init_game():
    global snake, snake_entities, score, interval, direction, pending, state, timer
    for e in snake_entities:
        destroy(e)
    snake = [(HALF, HALF), (HALF, HALF - 1), (HALF, HALF - 2)]
    direction = (0, 1)
    pending = None
    score = 0
    interval = 0.22
    timer = 0.0
    state = 'playing'
    message_text.text = ''
    score_text.text = 'Score: 0'
    snake_entities = []
    for i, p in enumerate(snake):
        e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                   position=cell_pos(p),
                   color=head_color if i == 0 else body_color)
        snake_entities.append(e)
    spawn_food()


def game_over():
    global state
    state = 'over'
    message_text.text = 'GAME OVER\nPress R to restart'


def tick():
    global direction, pending, snake, score, interval, timer
    if pending is not None:
        direction = pending
        pending = None

    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        game_over()
        return
    if (nx, ny) in snake:
        game_over()
        return

    snake.insert(0, (nx, ny))
    if len(snake_entities) > 1:
        snake_entities[0].color = body_color
    head_ent = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                      position=cell_pos((nx, ny)), color=head_color)
    snake_entities.insert(0, head_ent)

    if (nx, ny) == food_pos:
        score += 1
        score_text.text = 'Score: %d' % score
        interval = max(0.07, interval - 0.006)
        spawn_food()
    else:
        px, py = snake.pop()
        destroy(snake_entities.pop())


def set_dir(d):
    global pending
    if d[0] == -direction[0] and d[1] == -direction[1]:
        return
    pending = d


def input(key):
    if state == 'playing':
        if key in ('w', 'up arrow'):
            set_dir((0, 1))
        elif key in ('s', 'down arrow'):
            set_dir((0, -1))
        elif key in ('a', 'left arrow'):
            set_dir((-1, 0))
        elif key in ('d', 'right arrow'):
            set_dir((1, 0))
    if key == 'r':
        init_game()


def update():
    global timer
    if state == 'playing':
        timer += time.dt
        if timer >= interval:
            timer = 0.0
            tick()
    if food.enabled:
        food.rotation_y += time.dt * 120
        food.rotation_x += time.dt * 60


init_game()
app.run()
