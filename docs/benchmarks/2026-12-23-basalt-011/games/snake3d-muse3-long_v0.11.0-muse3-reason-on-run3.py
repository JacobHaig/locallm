from ursina import *
import random
import math

GRID_SIZE = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07

app = Ursina()
window.title = "3D Snake"
window.borderless = False

camera.position = Vec3(0, 30, -20)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 45

# Board
Entity(model='cube', scale=(GRID_SIZE, 0.5, GRID_SIZE), position=(0, -0.25, 0), color=color.dark_gray)

# Walls
Entity(model='cube', scale=(GRID_SIZE + 1, 1, 1), position=(0, 0.5, GRID_SIZE / 2 + 0.5), color=color.light_gray)
Entity(model='cube', scale=(GRID_SIZE + 1, 1, 1), position=(0, 0.5, -GRID_SIZE / 2 - 0.5), color=color.light_gray)
Entity(model='cube', scale=(1, 1, GRID_SIZE + 1), position=(GRID_SIZE / 2 + 0.5, 0.5, 0), color=color.light_gray)
Entity(model='cube', scale=(1, 1, GRID_SIZE + 1), position=(-GRID_SIZE / 2 - 0.5, 0.5, 0), color=color.light_gray)

snake = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food_entity = None
score = 0
move_interval = START_INTERVAL
move_timer = 0.0
game_over = False
pulse_time = 0.0

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-1, 1), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3, color=color.red, visible=False)

def grid_to_world(pos):
    return Vec3(pos[0] - GRID_SIZE / 2 + 0.5, 0.5, pos[1] - GRID_SIZE / 2 + 0.5)

def create_segment(pos, is_head=False):
    return Entity(
        model='cube',
        position=grid_to_world(pos),
        scale=0.85,
        color=color.yellow if is_head else color.green,
    )

def spawn_food():
    global food_pos, food_entity
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free:
        return
    if food_entity:
        food_entity.destroy()
    food_pos = random.choice(free)
    world = grid_to_world(food_pos)
    food_entity = Entity(
        model='cube',
        position=Vec3(world.x, 0.6, world.z),
        scale=0.7,
        color=color.red,
    )

def reset_game():
    global snake, snake_entities, direction, next_direction, score
    global move_interval, move_timer, game_over, food_pos, food_entity
    for entity in snake_entities:
        entity.destroy()
    snake_entities = []
    if food_entity:
        food_entity.destroy()
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_interval = START_INTERVAL
    move_timer = 0.0
    game_over = False
    for i, pos in enumerate(snake):
        snake_entities.append(create_segment(pos, is_head=(i == 0)))
    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    game_over_text.visible = False
    spawn_food()

def set_game_over():
    global game_over
    game_over = True
    game_over_text.text = f'Game Over!\nScore: {score}\nPress R to restart'
    game_over_text.visible = True

def step_snake():
    global direction, score, move_interval
    direction = next_direction
    head_x, head_y = snake[0]
    new_head = (head_x + direction[0], head_y + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return

    eating = (new_head == food_pos)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return

    if snake_entities:
        snake_entities[0].color = color.green

    snake.insert(0, new_head)
    snake_entities.insert(0, create_segment(new_head, is_head=True))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_INTERVAL, move_interval - 0.01)
        spawn_food()
    else:
        snake.pop()
        tail_entity = snake_entities.pop()
        tail_entity.destroy()

def input(key):
    global next_direction
    if isinstance(key, str):
        key = key.lower()
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('up', 'w'):
        if next_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down', 's'):
        if next_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left', 'a'):
        if next_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right', 'd'):
        if next_direction != (-1, 0):
            next_direction = (1, 0)

def update(dt):
    global move_timer, pulse_time
    if food_entity and food_pos is not None:
        pulse_time += dt
        world = grid_to_world(food_pos)
        food_entity.position = Vec3(world.x, 0.6 + math.sin(pulse_time * 4) * 0.1, world.z)
        food_entity.rotation_y += 90 * dt
    if game_over:
        return
    move_timer += dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step_snake()

reset_game()
app.run()
