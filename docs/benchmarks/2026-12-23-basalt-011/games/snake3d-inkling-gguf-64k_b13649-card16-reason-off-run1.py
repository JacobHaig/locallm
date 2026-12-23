from ursina import Ursina, Entity, Text, color, camera, window, time
import random

app = Ursina()

GRID = 20
CELL = 1.0
HALF = GRID / 2.0

window.title = 'Snake'
window.borderless = False

camera.position = (0, 26, -17)
camera.rotation_x = -55
camera.fov = 60

board = Entity(model='cube', scale=(GRID + 0.6, 0.4, GRID + 0.6), color=color.dark_gray, position=(0, -0.2, 0))

# Border walls
wall_h = 0.8
wall_t = 0.4
wall_y = wall_h / 2
wall_color = color.gray
Entity(model='cube', scale=(GRID + 0.6, wall_h, wall_t), color=wall_color, position=(0, wall_y, -HALF - 0.3))
Entity(model='cube', scale=(GRID + 0.6, wall_h, wall_t), color=wall_color, position=(0, wall_y, HALF + 0.3))
Entity(model='cube', scale=(wall_t, wall_h, GRID + 0.6), color=wall_color, position=(-HALF - 0.3, wall_y, 0))
Entity(model='cube', scale=(wall_t, wall_h, GRID + 0.6), color=wall_color, position=(HALF + 0.3, wall_y, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-1, 0))
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3, color=color.red, origin=(0, 0), visible=False)

food_entity = Entity(model='cube', scale=0.7, color=color.red)
snake_entities = []

snake = []
direction = (1, 0)
pending_dir = (1, 0)
food = (0, 0)
score = 0
game_over = False
step_timer = 0.0


def cell_to_world(x, z):
    return (x - HALF + 0.5, z - HALF + 0.5)


def free_cells():
    occupied = set(snake)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]


def spawn_food():
    global food
    cells = free_cells()
    if not cells:
        food = (-1, -1)
        return
    food = random.choice(cells)


def reset():
    global snake, direction, pending_dir, score, game_over, step_timer
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    spawn_food()
    game_over_text.visible = False


def set_pending(dx, dz):
    global pending_dir
    if game_over:
        return
    if (dx, dz) == (-direction[0], -direction[1]) and len(snake) > 1:
        return
    pending_dir = (dx, dz)


def current_interval():
    return max(0.07, 0.20 - score * 0.006)


def move_step():
    global snake, direction, score, game_over, food
    direction = pending_dir
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        game_over = True
        game_over_text.visible = True
        return

    will_eat = (nx, nz) == food
    body_to_check = snake if will_eat else snake[:-1]
    if (nx, nz) in body_to_check:
        game_over = True
        game_over_text.visible = True
        return

    snake.insert(0, (nx, nz))
    if will_eat:
        score += 1
        spawn_food()
    else:
        snake.pop()


def sync_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=0.9, color=color.lime)
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()

    for i, (x, z) in enumerate(snake):
        wx, wz = cell_to_world(x, z)
        snake_entities[i].position = (wx, 0.45, wz)
        snake_entities[i].color = color.yellow if i == 0 else color.lime

    if food[0] >= 0:
        fx, fz = cell_to_world(food[0], food[1])
        food_entity.visible = True
        food_entity.position = (fx, 0.4, fz)
        food_entity.rotation_y += 0.05
    else:
        food_entity.visible = False


def input(key):
    if key == 'left' or key == 'a':
        set_pending(-1, 0)
    elif key == 'right' or key == 'd':
        set_pending(1, 0)
    elif key == 'up' or key == 'w':
        set_pending(0, 1)
    elif key == 'down' or key == 's':
        set_pending(0, -1)
    elif key == 'r':
        reset()


def update():
    global step_timer
    if not game_over:
        step_timer += time.dt
        interval = current_interval()
        while step_timer >= interval and not game_over:
            step_timer -= interval
            move_step()
    sync_entities()
    score_text.text = f'Score: {score}'


reset()
app.run()
