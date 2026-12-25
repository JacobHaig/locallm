import random
from ursina import *

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_OFFSET = GRID_SIZE / 2.0

# Game state
snake = []
food = None
score = 0
speed = 0.15
game_over = False
direction = (0, 1)
next_direction = (0, 1)

# Create board
board = Entity(
    model='cube',
    color=color(0.1, 0.1, 0.15),
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    position=(0, -0.05, 0)
)

# Create snake body
snake_body = []
snake_head = None

def create_snake_segment(x, z, is_head=False):
    if is_head:
        entity = Entity(
            model='cube',
            color=color(0.2, 0.8, 0.3),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(x, 0.45, z)
        )
        return entity
    else:
        entity = Entity(
            model='cube',
            color=color(0.15, 0.6, 0.25),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(x, 0.45, z)
        )
        return entity

def create_food():
    global food
    if food:
        food.destroy()
    
    # Find a random free cell
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in snake:
                free_cells.append((x, z))
    
    if not free_cells:
        return None
    
    x, z = random.choice(free_cells)
    food = Entity(
        model='cube',
        color=color(1.0, 0.2, 0.2),
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(x, 0.45, z)
    )
    return food

def reset_game():
    global snake, food, score, speed, game_over, direction, next_direction, snake_body, snake_head
    
    snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
    score = 0
    speed = 0.15
    game_over = False
    direction = (0, 1)
    next_direction = (0, 1)
    
    # Clear existing snake segments
    for seg in snake_body:
        seg.destroy()
    snake_body = []
    
    # Create initial snake
    for i, (x, z) in enumerate(snake):
        if i == 0:
            snake_head = create_snake_segment(x, z, is_head=True)
        else:
            snake_body.append(create_snake_segment(x, z))
    
    create_food()
    update_score()

def update_score():
    global score
    score_text.text = f"Score: {score}"

def move_snake():
    global snake, food, score, speed, game_over, snake_body, snake_head
    
    if game_over:
        return
    
    # Update direction
    direction = next_direction
    
    # Calculate new head position
    head_x, head_z = snake[0]
    new_head_x = head_x + direction[0]
    new_head_z = head_z + direction[1]
    
    # Check wall collision
    if new_head_x < 0 or new_head_x >= GRID_SIZE or new_head_z < 0 or new_head_z >= GRID_SIZE:
        game_over = True
        return
    
    # Check self collision
    if (new_head_x, new_head_z) in snake[1:]:
        game_over = True
        return
    
    # Move snake
    snake.insert(0, (new_head_x, new_head_z))
    
    # Check if food was eaten
    if food and (new_head_x, new_head_z) == (food.position.x, food.position.z):
        score += 1
        update_score()
        # Increase speed gradually
        speed = min(speed + 0.005, 0.5)
        # Don't remove tail (snake grows)
        create_food()
    else:
        # Remove tail
        snake.pop()
    
    # Update snake head position
    snake_head.position = (new_head_x, 0.45, new_head_z)
    
    # Update snake body positions
    for i, seg in enumerate(snake_body):
        if i < len(snake) - 1:
            seg.position = (snake[i + 1][0], 0.45, snake[i + 1][1])
        else:
            seg.destroy()
            snake_body.pop()
    
    # If snake grew, add new body segment
    if len(snake) > len(snake_body) + 1:
        new_seg = create_snake_segment(snake[-1][0], snake[-1][1])
        snake_body.append(new_seg)

def on_key_press(key):
    global next_direction, game_over
    
    if game_over:
        if key == 'r':
            reset_game()
        return
    
    if key in ('up', 'w'):
        if direction != (0, -1):
            next_direction = (0, -1)
    elif key in ('down', 's'):
        if direction != (0, 1):
            next_direction = (0, 1)
    elif key in ('left', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)

def on_update(dt):
    global game_over
    
    if game_over:
        return
    
    # Move snake based on speed
    move_snake()

def show_game_over():
    global game_over
    if not game_over:
        game_over = True
        # Show game over text
        game_over_text = Entity(
            model='text',
            text='Game Over',
            color=color(1, 0, 0),
            scale=3,
            position=(0, 2, 0)
        )
        restart_text = Entity(
            model='text',
            text='Press R to Restart',
            color=color(1, 1, 1),
            scale=1.5,
            position=(0, 1, 0)
        )

# Initialize
reset_game()

# Score text
score_text = Entity(
    model='text',
    text='Score: 0',
    color=color(1, 1, 1),
    scale=1.5,
    position=(0, 3, 0)
)

# Camera setup
camera.position = (0, 15, 15)
camera.look_at(0, 0, 0)

# Input handling
input.bind(on_key_press)

# Game loop
def game_loop():
    global game_over
    if not game_over:
        move_snake()
    else:
        if not hasattr(app, '_game_over_shown'):
            show_game_over()
            app._game_over_shown = True

# Use a timer for movement
move_timer = 0

def update(dt):
    global move_timer, game_over
    
    if game_over:
        return
    
    move_timer += dt
    if move_timer >= speed:
        move_timer = 0
        move_snake()

# Override update
app.update = update

# Run the app
app.run()
