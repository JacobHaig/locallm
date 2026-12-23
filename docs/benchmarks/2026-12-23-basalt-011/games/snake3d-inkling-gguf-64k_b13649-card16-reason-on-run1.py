from ursina import *
import random
import math

GRID = 20
HALF = GRID / 2

app = Ursina()
window.title = '3D Snake'
window.color = color.black

camera = Camera(position=(0, 19, -17))
camera.look_at(0, 0, 0)

# Board
board = Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.11, 0), color=color.dark_gray)
for i in range(GRID + 1):
    p = i - HALF
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.0, p), color=color.gray)
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.0, 0), color=color.gray)

# Border
Entity(model='cube', scale=(GRID + 0.7, 0.5, 0.3), position=(0, 0.05, HALF + 0.15), color=color.light_gray)
Entity(model='cube', scale=(GRID + 0.7, 0.5, 0.3), position=(0, 0.05, -HALF - 0.15), color=color.light_gray)
Entity(model='cube', scale=(0.3, 0.5, GRID + 0.7), position=(HALF + 0.15, 0.05, 0), color=color.light_gray)
Entity(model='cube', scale=(0.3, 0.5, GRID + 0.7), position=(-HALF - 0.15, 0.05, 0), color=color.light_gray)

score_text = Text(text='Score: 0', position=(0, 0.42), scale=2.2, color=color.white, origin=(0.5, 0.5))
hint_text = Text(text='Arrows / WASD steer - R restart', position=(0, -0.45), scale=1.4, color=color.gray, origin=(0.5, 0.5))
game_over_text = Text(text='GAME OVER - Press R to Restart', position=(0, 0.05), scale=4, color=color.red, origin=(0.5, 0.5), visible=False)

direction = (1, 0)
dir_queue = []
snake = []
segments = []
food_cell = None
food_entity = None
score = 0
game_over = False
step_timer = 0.0


def grid_to_world(gx, gz):
    return (gx - (GRID - 1) / 2, gz - (GRID - 1) / 2)


def create_segment():
    return Entity(model='cube', scale=0.88, color=color.lime, position=(0, 0.5, 0))


def set_segment(e, index, cell):
    x, z = grid_to_world(cell[0], cell[1])
    e.position = (x, 0.5, z)
    e.color = color.orange if index == 0 else color.lime


def sync_positions():
    for i, cell in enumerate(snake):
        set_segment(segments[i], i, cell)


def update_score_text():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food_cell, food_entity, game_over
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game('YOU WIN - Press R to Restart')
        return
    food_cell = random.choice(free)
    if food_entity is not None:
        food_entity.destroy()
    x, z = grid_to_world(food_cell[0], food_cell[1])
    food_entity = Entity(model='cube', scale=0.6, color=color.red, position=(x, 0.5, z))


def end_game(message='GAME OVER - Press R to Restart'):
    global game_over
    game_over = True
    game_over_text.text = message
    game_over_text.visible = True


def reset():
    global direction, dir_queue, snake, segments, food_cell, food_entity, score, game_over, step_timer
    for e in segments:
        e.destroy()
    if food_entity is not None:
        food_entity.destroy()
    segments = []
    food_entity = None
    snake = []
    score = 0
    game_over = False
    step_timer = 0.0
    dir_queue = []
    direction = (1, 0)
    snake = [(10, 10), (9, 10), (8, 10)]
    segments = [create_segment() for _ in snake]
    sync_positions()
    spawn_food()
    if not game_over:
        game_over_text.visible = False
    update_score_text()


def step_delay():
    return max(0.06, 0.22 - score * 0.012)


def move():
    global direction, score, game_over
    if dir_queue:
        direction = dir_queue.pop(0)
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return

    eating = (new_head == food_cell)
    occupied = set(snake) if eating else set(snake[:-1])
    if new_head in occupied:
        end_game()
        return

    if eating:
        score += 1
        update_score_text()
        snake.insert(0, new_head)
        segments.insert(0, create_segment())
        spawn_food()
    else:
        snake.pop()
        snake.insert(0, new_head)
        segments.pop()

    sync_positions()


def input(key):
    if key == 'r':
        reset()
        return
    if game_over:
        return
    d = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }.get(key)
    if d is None:
        return
    cur = dir_queue[-1] if dir_queue else direction
    if d == (-cur[0], -cur[1]) or d == cur:
        return
    if len(dir_queue) < 2:
        dir_queue.append(d)


def update():
    if food_entity is not None:
        food_entity.scale = 0.55 + 0.12 * abs(math.sin(time.time * 4))
    if not game_over:
        step_timer += time.dt
        if step_timer >= step_delay():
            step_timer = 0.0
            move()


reset()
app.run()
