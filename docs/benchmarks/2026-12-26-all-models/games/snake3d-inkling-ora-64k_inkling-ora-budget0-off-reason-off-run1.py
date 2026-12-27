import random
from ursina import *

# Grid setup
GRID = 20
CELL = 1.0
BOARD_SIZE = GRID * CELL

app = Ursina()

# Camera looking down at an angle
camera = Entity(
    position=(0, 0, 0),
    rotation=(-55, 0, 0),
    scale=1,
    parent=scene
)
camera.position = (0, 0, 0)
camera.look_at((0, 0, 0))

# Board
board = Entity(
    model='plane.obj',
    scale=(BOARD_SIZE, BOARD_SIZE, 1),
    rotation=(90, 0, 0),
    color=color.dark_green,
    texture='grid.png',
    parent=scene
)

# Grid lines
for i in range(GRID + 1):
    pos = -BOARD_SIZE / 2 + i * CELL
    Entity(
        model='cube.obj',
        scale=(BOARD_SIZE, 0.05, 0.05),
        position=(0, 0, pos),
        color=color.gray,
        parent=scene
    )
    Entity(
        model='cube.obj',
        scale=(0.05, BOARD_SIZE, 0.05),
        position=(pos, 0, 0),
        color=color.gray,
        parent=scene
    )

# Score text
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    parent=camera
)

# Game state
snake = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
speed = 0.25
move_timer = 0.0

# Snake head and body entities
head = Entity(model='cube.obj', scale=(0.9, 0.9, 0.9), color=color.green, parent=scene)
body_entities = []

def cell_to_world(x, y):
    return (x - GRID / 2 + 0.5, 0, y - GRID / 2 + 0.5)

def world_to_cell(x, z):
    return (int(x + GRID / 2), int(z + GRID / 2))

def random_food():
    global food
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        return
    fx, fy = random.choice(free)
    if food is None:
        food = Entity(model='cube.obj', scale=(0.6, 0.6, 0.6), color=color.red, parent=scene)
    food.position = cell_to_world(fx, fy)
    food.x, food.y = fx, fy

def reset_game():
    global snake, direction, next_direction, food, score, game_over, speed, move_timer
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = 0.25
    move_timer = 0.0
    # Remove old body entities
    for e in body_entities:
        destroy(e)
    body_entities.clear()
    if food is not None:
        destroy(food)
        food = None
    # Create body entities
    for i, (x, y) in enumerate(snake):
        if i == 0:
            continue
        e = Entity(model='cube.obj', scale=(0.8, 0.8, 0.8), color=color.dark_green, parent=scene)
        e.position = cell_to_world(x, y)
        body_entities.append(e)
    head.position = cell_to_world(*snake[0])
    random_food()
    score_text.text = 'Score: 0'

def update_score():
    score_text.text = f'Score: {score}'

def game_over_screen():
    global game_over
    game_over = True
    # Show game over text
    Text(text='GAME OVER - Press R to restart', position=(0, 0), scale=3, color=color.red, parent=camera)

def input(key):
    global next_direction, game_over
    if key == 'up' or key == 'w':
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key == 'down' or key == 's':
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key == 'left' or key == 'a':
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key == 'right' or key == 'd':
        if direction != (1, 0):
            next_direction = (1, 0)
    elif key == 'r':
        reset_game()

def update():
    global move_timer, direction, next_direction, snake, food, score, game_over, speed
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0.0
        direction = next_direction
        head_x, head_y = snake[0]
        new_head = (head_x + direction[0], head_y + direction[1])
        # Check wall collision
        if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
            game_over_screen()
            return
        # Check self collision
        if new_head in snake:
            game_over_screen()
            return
        snake.insert(0, new_head)
        # Check food
        if food is not None and new_head == (food.x, food.y):
            score += 1
            speed = max(0.08, speed - 0.01)
            update_score()
            random_food()
            # Add new body entity
            e = Entity(model='cube.obj', scale=(0.8, 0.8, 0.8), color=color.dark_green, parent=scene)
            e.position = cell_to_world(*snake[-1])
            body_entities.append(e)
        else:
            snake.pop()
            if body_entities:
                e = body_entities.pop()
                destroy(e)
        # Update head position
        head.position = cell_to_world(*snake[0])
        # Update body positions
        for i, (x, y) in enumerate(snake[1:]):
            if i < len(body_entities):
                body_entities[i].position = cell_to_world(x, y)

reset_game()
app.run()
