from ursina import Ursina, Entity, Text, color, camera, window, time, destroy
import random
import math

app = Ursina()
window.title = 'Snake'

GRID = 20
HALF = GRID / 2.0

camera.position = (0, 24, 16)
camera.look_at(0, 0, 0)

board = Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.11, 0), color=color.dark_gray)
for i in range(GRID + 1):
    z = i - HALF
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.0, z), color=color.gray)
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(z, 0.0, 0), color=color.gray)

score_text = Text(text='Score: 0', position=(-0.9, 0.45), scale=2, color=color.white, origin=('left', 'top'))
game_over_text = Text(text='', position=(0, 0), scale=4, color=color.red, origin=('center', 'center'), visible=False)

snake = []
segment_entities = []
food_entity = None
food_cell = (0, 0)
current_dir = (1, 0)
desired_dir = (1, 0)
score = 0
state = 'playing'
move_timer = 0.0


def cell_pos(c, r):
    return (c - (HALF - 0.5), 0.25, r - (HALF - 0.5))


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food_cell, food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None
    occupied = set(snake)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    food_cell = random.choice(free)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.red, position=cell_pos(*food_cell))


def rebuild_snake():
    global segment_entities
    for e in segment_entities:
        destroy(e)
    segment_entities = []
    for i, (c, r) in enumerate(snake):
        e = Entity(model='cube', scale=(0.9, 0.5, 0.9),
                   color=(color.yellow if i == 0 else color.lime),
                   position=cell_pos(c, r))
        segment_entities.append(e)


def step_interval():
    return max(0.07, 0.20 - score * 0.008)


def game_over():
    global state
    state = 'over'
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R'
    game_over_text.visible = True


def step():
    global snake, current_dir, score, state
    dc, dr = desired_dir
    current_dir = desired_dir
    head = snake[0]
    new_head = (head[0] + dc, head[1] + dr)
    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over()
        return
    if new_head in snake[:-1]:
        game_over()
        return
    snake.insert(0, new_head)
    if new_head == food_cell:
        score += 1
        update_score()
        spawn_food()
    else:
        snake.pop()
    rebuild_snake()


def reset():
    global snake, current_dir, desired_dir, score, state, move_timer, food_entity, segment_entities
    for e in segment_entities:
        destroy(e)
    segment_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    current_dir = (1, 0)
    desired_dir = (1, 0)
    score = 0
    state = 'playing'
    move_timer = 0.0
    update_score()
    game_over_text.visible = False
    spawn_food()
    rebuild_snake()


def input(key):
    global desired_dir
    if key == 'r':
        reset()
        return
    if state != 'playing':
        return
    dirs = {
        'up': (0, -1), 'w': (0, -1),
        'down': (0, 1), 's': (0, 1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    if key in dirs:
        d = dirs[key]
        if (d[0], d[1]) == (-current_dir[0], -current_dir[1]):
            return
        desired_dir = d


def update():
    global move_timer
    if state == 'playing':
        move_timer += time.dt
        if move_timer >= step_interval():
            move_timer = 0.0
            step()
    if food_entity:
        food_entity.rotation_y += time.dt * 4
        food_entity.y = 0.35 + math.sin(time.time * 4) * 0.1


reset()
app.run()
