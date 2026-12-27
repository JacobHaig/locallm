from ursina import *
import random
import math

GRID_SIZE = 20
START_INTERVAL = 0.35
MIN_INTERVAL = 0.12

snake = []
direction = (1, 0)
pending_direction = (1, 0)
food = (5, 5)
score = 0
move_interval = START_INTERVAL
step_timer = 0.0
pulse_time = 0.0
game_over = False
snake_entities = []

app = Ursina(title='3D Snake', background_color=color.black)

camera.position = (0, 26, -17)
camera.look_at((0, 0, 0))

score_text = Text("Score: 0", position=(0.5, 0.92), scale=1.2, color=color.white, origin_x='center', origin_y='center')
game_over_text = Text("Game Over! Press R to restart", position=(0.5, 0.5), scale=2, color=color.red, origin_x='center', origin_y='center')
game_over_text.visible = False
game_over_text.disable()
instructions_text = Text("Arrow Keys / WASD to move - R to restart", position=(0.5, 0.06), scale=0.8, color=color.white, origin_x='center', origin_y='center')

food_entity = Entity(model='cube', color=color.red, scale=(0.9, 0.9, 0.9), position=(0, 0.45, 0))

def build_board():
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            tile_color = color.rgb(180, 180, 180) if (x + z) % 2 == 0 else color.rgb(80, 80, 80)
            Entity(model='cube', position=(x - 9.5, -0.1, z - 9.5), scale=(0.95, 0.2, 0.95), color=tile_color)
    Entity(model='cube', position=(0, 1, -10.5), scale=(21, 2, 1), color=color.red)
    Entity(model='cube', position=(0, 1, 10.5), scale=(21, 2, 1), color=color.red)
    Entity(model='cube', position=(-10.5, 1, 0), scale=(1, 2, 21), color=color.red)
    Entity(model='cube', position=(10.5, 1, 0), scale=(1, 2, 21), color=color.red)

def spawn_food():
    global food, game_over
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in snake]
    if not free_cells:
        game_over = True
        game_over_text.visible = True
        game_over_text.enable()
        return
    food = random.choice(free_cells)
    food_entity.position = (food[0] - 9.5, 0.45, food[1] - 9.5)

def update_snake_visuals():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', color=color.green, scale=(0.9, 0.9, 0.9)))
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, cell in enumerate(snake):
        snake_entities[i].position = (cell[0] - 9.5, 0.45, cell[1] - 9.5)
        snake_entities[i].color = color.yellow if i == 0 else color.green

def reset_game():
    global snake, direction, pending_direction, score, move_interval, step_timer, game_over, snake_entities
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    move_interval = START_INTERVAL
    step_timer = 0.0
    game_over = False
    score_text.text = "Score: 0"
    game_over_text.visible = False
    game_over_text.disable()
    spawn_food()
    update_snake_visuals()

def move_snake():
    global direction, pending_direction, score, move_interval, game_over, snake
    if game_over:
        return
    if pending_direction != direction:
        direction = pending_direction
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        game_over_text.visible = True
        game_over_text.enable()
        return
    eating = new_head == food
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.visible = True
        game_over_text.enable()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        move_interval = max(MIN_INTERVAL, START_INTERVAL - 0.015 * score)
        score_text.text = f"Score: {score}"
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()

def set_direction(new_direction):
    global pending_direction
    if game_over:
        return
    if new_direction == direction:
        return
    if new_direction == (-direction[0], -direction[1]):
        return
    pending_direction = new_direction

def input(key):
    if key in ('r', 'R'):
        reset_game()
        return
    if game_over:
        return
    if key in ('up arrow', 'w', 'W'):
        set_direction((0, 1))
    elif key in ('down arrow', 's', 'S'):
        set_direction((0, -1))
    elif key in ('right arrow', 'd', 'D'):
        set_direction((1, 0))
    elif key in ('left arrow', 'a', 'A'):
        set_direction((-1, 0))

def update():
    global step_timer, pulse_time
    if game_over:
        return
    step_timer += dt
    if step_timer >= move_interval:
        step_timer = 0.0
        move_snake()
    pulse_time += dt
    s = 0.9 + 0.08 * math.sin(pulse_time * 5)
    food_entity.scale = (s, s, s)

build_board()
reset_game()
app.run()
