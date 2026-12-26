import random
from ursina import *

GRID_SIZE = 20
INITIAL_INTERVAL = 0.18
MIN_INTERVAL = 0.07

def grid_to_world(pos):
    return Vec3(pos[0] - GRID_SIZE / 2 + 0.5, 0.6, pos[1] - GRID_SIZE / 2 + 0.5)

app = Ursina()
window.title = "3D Snake"

camera.position = Vec3(0, 24, 16)
camera.rotation = Vec3(55, 0, 0)

# Board base
Entity(model='cube', scale=(GRID_SIZE + 0.6, 0.6, GRID_SIZE + 0.6),
       position=(0, -0.3, 0), color=color.rgb(25, 25, 35))

# Checkerboard tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        c = color.rgb(200, 200, 200) if (x + z) % 2 == 0 else color.rgb(150, 150, 150)
        Entity(model='cube', scale=(1, 0.2, 1),
               position=(x - GRID_SIZE / 2 + 0.5, 0.0, z - GRID_SIZE / 2 + 0.5), color=c)

# Border walls
Entity(model='cube', scale=(GRID_SIZE + 1.5, 0.5, 0.5),
       position=(0, 0.25, -GRID_SIZE / 2 - 0.5), color=color.dark_gray)
Entity(model='cube', scale=(GRID_SIZE + 1.5, 0.5, 0.5),
       position=(0, 0.25, GRID_SIZE / 2 + 0.5), color=color.dark_gray)
Entity(model='cube', scale=(0.5, 0.5, GRID_SIZE + 1.5),
       position=(-GRID_SIZE / 2 - 0.5, 0.25, 0), color=color.dark_gray)
Entity(model='cube', scale=(0.5, 0.5, GRID_SIZE + 1.5),
       position=(GRID_SIZE / 2 + 0.5, 0.25, 0), color=color.dark_gray)

food_entity = Entity(model='cube', scale=0.7, position=Vec3(0, 0.6, 0), color=color.red)

score_text = Text(text='Score: 0', position=window.top_left + Vec2(0.12, -0.08), scale=2)
game_over_text = Text(text='', position=Vec2(0, 0.1), scale=3.5, color=color.red)
instructions_text = Text(text='Arrow Keys / WASD to steer  |  R to restart',
                         position=Vec2(0, -0.92), scale=1.5)

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
score = 0
move_interval = INITIAL_INTERVAL
move_timer = 0.0
game_over = False

def sync_snake():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.green))
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = color.rgb(120, 255, 120) if i == 0 else color.rgb(40, 180, 40)

def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free:
        return
    food_pos = random.choice(free)
    food_entity.position = grid_to_world(food_pos)

def set_game_over():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER!\nScore: {score}\nPress R to restart'

def reset_game():
    global snake, direction, pending_direction, score, move_interval, move_timer, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    move_interval = INITIAL_INTERVAL
    move_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    sync_snake()
    spawn_food()

def step():
    global direction, pending_direction, score, move_interval
    if pending_direction != (-direction[0], -direction[1]):
        direction = pending_direction
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return
    eating = (new_head == food_pos)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        move_interval = max(MIN_INTERVAL, move_interval - 0.006)
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
    sync_snake()

def input(key):
    global pending_direction
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    mapping = {
        'up': (0, -1), 'w': (0, -1),
        'down': (0, 1), 's': (0, 1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        new_dir = mapping[key]
        if new_dir != (-direction[0], -direction[1]):
            pending_direction = new_dir

def update():
    global move_timer
    food_entity.rotation_y += dt * 90
    if game_over:
        return
    move_timer += dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        step()

reset_game()
app.run()
