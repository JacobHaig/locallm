import random
from ursina import *

GRID_SIZE = 20

app = Ursina(title='3D Snake')

camera.position = (0, 24, -16)
camera.rotation_x = 55

# Ground
Entity(model='cube', scale=(50, 1, 50), position=(0, -1.2, 0), color=rgb(25, 25, 25))

# Board tiles
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        Entity(
            model='cube',
            position=(x - 9.5, -0.1, y - 9.5),
            scale=(1, 0.2, 1),
            color=rgb(46, 135, 60) if (x + y) % 2 == 0 else rgb(62, 160, 75),
        )

# Walls
Entity(model='cube', scale=(22, 2, 1.2), position=(0, 0.6, -10.6), color=color.gray)
Entity(model='cube', scale=(22, 2, 1.2), position=(0, 0.6, 10.6), color=color.gray)
Entity(model='cube', scale=(1.2, 2, 22), position=(-10.6, 0.6, 0), color=color.gray)
Entity(model='cube', scale=(1.2, 2, 22), position=(10.6, 0.6, 0), color=color.gray)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, origin=(-1, 1), color=color.white)
game_over_text = Text(text='GAME OVER - Press R to restart', position=(0, 0.05), scale=3, origin=(0, 0), color=color.red)
game_over_text.visible = False
help_text = Text(text='Arrow Keys / WASD to move', position=(0, -0.45), scale=1.5, origin=(0, -1), color=color.white)

snake = []
direction = (1, 0)
next_direction = (1, 0)
food_position = None
score = 0
game_over = False
move_interval = 0.15
move_timer = 0.0
snake_entities = []
food = None


def grid_to_world(pos):
    return (pos[0] - 9.5, 0.45, pos[1] - 9.5)


def end_game():
    global game_over
    game_over = True
    game_over_text.visible = True


def create_segment(pos):
    entity = Entity(model='cube', position=grid_to_world(pos), scale=0.9, color=rgb(45, 190, 75))
    snake_entities.append(entity)
    return entity


def refresh_snake():
    for i, pos in enumerate(snake):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(pos)
            snake_entities[i].color = rgb(160, 255, 110) if i == 0 else rgb(45, 190, 75)


def spawn_food():
    global food, food_position
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food is None:
        food = Entity(model='cube', position=grid_to_world(food_position), scale=0.75, color=color.red)
    else:
        food.position = grid_to_world(food_position)


def reset_game():
    global snake, direction, next_direction, score, game_over, move_interval, move_timer, snake_entities, food
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    if food is not None:
        destroy(food)
        food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_interval = 0.15
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    for pos in snake:
        create_segment(pos)
    refresh_snake()
    spawn_food()


def move_snake():
    global direction, next_direction, score, move_interval
    direction = next_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        end_game()
        return
    eating = new_head == food_position
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.06, move_interval - 0.007)
        spawn_food()
        create_segment(new_head)
    else:
        snake.pop()
    refresh_snake()


def input(key):
    global next_direction
    if key in ('r', 'R'):
        reset_game()
        return
    if game_over:
        return
    if key in ('up', 'w', 'W'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down', 's', 'S'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left', 'a', 'A'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right', 'd', 'D'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(dt=None):
    global move_timer
    if dt is None:
        dt = time.dt
    if game_over:
        return
    move_timer += dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        move_snake()


reset_game()
app.run()
