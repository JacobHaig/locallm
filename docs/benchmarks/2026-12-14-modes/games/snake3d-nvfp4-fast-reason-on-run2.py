from ursina import *
import random

GRID_SIZE = 20
START_SPEED = 0.20
MIN_SPEED = 0.07
SPEED_DECREASE = 0.006

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (0, 22, -17)
camera.rotation = (55, 0, 0)


def grid_to_world(x, z):
    return Vec3(x - GRID_SIZE / 2 + 0.5, 0.5, z - GRID_SIZE / 2 + 0.5)


# Board floor and checkerboard pattern
Entity(model='cube', position=(0, -0.5, 0), scale=(GRID_SIZE, 1, GRID_SIZE),
       color=rgb(34, 90, 40))
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            p = grid_to_world(x, z)
            Entity(model='quad', position=(p.x, 0.01, p.z), rotation=(90, 0, 0),
                   color=rgb(44, 110, 52))

# Walls
wall_color = rgb(70, 70, 85)
for pos, scale in [
    ((0, 0.5, -GRID_SIZE / 2 - 0.5), (GRID_SIZE + 2, 1, 1)),
    ((0, 0.5,  GRID_SIZE / 2 + 0.5), (GRID_SIZE + 2, 1, 1)),
    ((-GRID_SIZE / 2 - 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
    (( GRID_SIZE / 2 + 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
controls_text = Text(text='Arrows / WASD to move - R to restart',
                     position=(-0.85, -0.45), scale=1.2, color=color.rgba(255, 255, 255, 180))
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      position=(0, 0.05), scale=3, color=color.red, enabled=False)

# Game state
snake = []
seg_entities = []
food = None
food_cell = None
direction = Vec3(1, 0, 0)
pending = Vec3(1, 0, 0)
score = 0
game_over = False

opposite = {
    Vec3(1, 0, 0): Vec3(-1, 0, 0),
    Vec3(-1, 0, 0): Vec3(1, 0, 0),
    Vec3(0, 0, 1): Vec3(0, 0, -1),
    Vec3(0, 0, -1): Vec3(0, 0, 1),
}


def make_segment(cell, is_head=False):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               color=rgb(180, 255, 80) if is_head else rgb(60, 200, 60))
    p = grid_to_world(*cell)
    e.position = p
    seg_entities.append(e)
    return e


def add_segment():
    make_segment(snake[-1])


def refresh_segments():
    for i, cell in enumerate(snake):
        e = seg_entities[i]
        e.color = rgb(180, 255, 80) if i == 0 else rgb(60, 200, 60)
        e.position = grid_to_world(*cell)


def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, color=color.red,
                  position=grid_to_world(*food_cell))


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True


def restart():
    global snake, seg_entities, food, food_cell, direction, pending
    global score, game_over
    for e in seg_entities:
        destroy(e)
    if food:
        destroy(food)
        food = None
    snake = [(5, 10), (4, 10), (3, 10)]
    seg_entities = []
    direction = Vec3(1, 0, 0)
    pending = Vec3(1, 0, 0)
    score = 0
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    for i, cell in enumerate(snake):
        make_segment(cell, is_head=(i == 0))
    spawn_food()
    invoke(step, delay=START_SPEED)


def step():
    global direction, pending, game_over, score
    direction = pending
    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))
    eating = (new_head == food_cell)

    body = set(snake)
    if not eating:
        body.discard(snake[-1])

    hit_wall = (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE)
    if hit_wall or new_head in body:
        end_game()
        return

    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment()
        spawn_food()
    else:
        snake.pop()

    refresh_segments()
    if not game_over:
        speed = max(MIN_SPEED, START_SPEED - score * SPEED_DECREASE)
        invoke(step, delay=speed)


def input(key):
    global pending, game_over
    new_dir = None
    if key in ('right arrow', 'd'):
        new_dir = Vec3(1, 0, 0)
    elif key in ('left arrow', 'a'):
        new_dir = Vec3(-1, 0, 0)
    elif key in ('up arrow', 'w'):
        new_dir = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        new_dir = Vec3(0, 0, -1)

    if new_dir and new_dir != opposite[direction]:
        pending = new_dir

    if key == 'r' and game_over:
        restart()


def update():
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + abs(sin(time.time() * 4)) * 0.25


restart()
app.run()
