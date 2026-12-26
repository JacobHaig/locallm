import random
from ursina import *

GRID_SIZE = 20
INITIAL_INTERVAL = 0.20
MIN_INTERVAL = 0.07
HEAD_COLOR = color.rgb(20, 200, 20)
BODY_COLOR = color.rgb(130, 255, 130)

snake = [(10, 10), (9, 10), (8, 10)]
direction = (1, 0)
pending_dirs = []
food_position = None
score = 0
game_over = False
move_timer = 0.0
move_interval = INITIAL_INTERVAL

camera.position = (0, 24, 16)
camera.look_at((0, 0, 0))

for row in range(GRID_SIZE):
    for col in range(GRID_SIZE):
        tile_color = color.rgb(65, 65, 65) if (row + col) % 2 == 0 else color.rgb(90, 90, 90)
        Entity(
            model='cube',
            scale=(0.98, 0.2, 0.98),
            position=(col - GRID_SIZE / 2 + 0.5, -0.1, row - GRID_SIZE / 2 + 0.5),
            color=tile_color,
        )

wall_color = color.rgb(190, 35, 35)
Entity(model='cube', scale=(GRID_SIZE + 2, 1, 1), position=(0, 0.5, -GRID_SIZE / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 2, 1, 1), position=(0, 0.5, GRID_SIZE / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID_SIZE + 2), position=(-GRID_SIZE / 2 - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID_SIZE + 2), position=(GRID_SIZE / 2 + 0.5, 0.5, 0), color=wall_color)

food = Entity(model='cube', scale=0.7, color=color.red, position=(0, 0.35, 0))

score_text = Text(text='Score: 0', parent=camera.ui, x=-0.85, y=0.45, scale=2, origin=(-1, 1))
game_over_text = Text(text='GAME OVER\nPress R to restart', parent=camera.ui, scale=3, origin=(0, 0), visible=False)

segment_entities = []


def grid_to_world(pos, y=0.45):
    return Vector3(pos[0] - GRID_SIZE / 2 + 0.5, y, pos[1] - GRID_SIZE / 2 + 0.5)


def spawn_food():
    global food_position
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free_cells:
        food_position = None
        food.visible = False
        return
    food_position = random.choice(free_cells)
    food.position = grid_to_world(food_position, y=0.35)
    food.visible = True


def sync_snake():
    while len(segment_entities) < len(snake):
        segment_entities.append(Entity(model='cube', scale=0.9, color=BODY_COLOR))
    while len(segment_entities) > len(snake):
        destroy(segment_entities.pop())
    for i, pos in enumerate(snake):
        entity = segment_entities[i]
        entity.position = grid_to_world(pos)
        entity.color = HEAD_COLOR if i == 0 else BODY_COLOR


def set_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True
    if segment_entities:
        segment_entities[0].color = color.red


def restart():
    global snake, direction, pending_dirs, score, game_over, move_timer, move_interval
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_dirs = []
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = INITIAL_INTERVAL
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()
    sync_snake()


def move_snake():
    global direction, move_interval, score
    if game_over:
        return
    if pending_dirs:
        direction = pending_dirs.pop(0)
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return
    eating = (new_head == food_position)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_INTERVAL, INITIAL_INTERVAL - score * 0.006)
        spawn_food()
    else:
        snake.pop()
    sync_snake()


def input(key):
    if key == 'r':
        restart()
        return
    if game_over:
        return
    mapping = {
        'up': (0, -1),
        'w': (0, -1),
        'down': (0, 1),
        's': (0, 1),
        'left': (-1, 0),
        'a': (-1, 0),
        'right': (1, 0),
        'd': (1, 0),
    }
    if key in mapping:
        new_dir = mapping[key]
        effective = pending_dirs[-1] if pending_dirs else direction
        if new_dir == effective:
            return
        if new_dir[0] == -effective[0] and new_dir[1] == -effective[1]:
            return
        if len(pending_dirs) < 2:
            pending_dirs.append(new_dir)


def update(dt):
    global move_timer
    if food.visible:
        food.rotation_y += dt * 100
    if game_over:
        return
    move_timer += dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        move_snake()


spawn_food()
sync_snake()

app.run()
