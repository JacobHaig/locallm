import random
from ursina import *

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_OFFSET = GRID_SIZE * CELL_SIZE / 2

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
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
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
            position=(x, 0.5, z)
        )
        return entity
    else:
        entity = Entity(
            model='cube',
            color=color(0.15, 0.6, 0.25),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(x, 0.5, z)
        )
        return entity

def reset_game():
    global snake, food, score, speed, game_over, direction, next_direction, snake_body, snake_head
    
    score = 0
    speed = 0.15
    game_over = False
    direction = (0, 1)
    next_direction = (0, 1)
    
    # Clear existing snake
    for seg in snake_body:
        seg.destroy()
    snake_body = []
    snake_head = None
    
    # Initialize snake in center
    center_x = GRID_SIZE // 2
    center_z = GRID_SIZE // 2
    snake = [(center_x, center_z)]
    
    # Create head
    head_x = (center_x + 0.5) * CELL_SIZE - BOARD_OFFSET
    head_z = (center_z + 0.5) * CELL_SIZE - BOARD_OFFSET
    snake_head = create_snake_segment(head_x, head_z, is_head=True)
    snake_body.append(snake_head)
    
    # Spawn food
    spawn_food()
    
    # Update score display
    score_label.text = f"Score: {score}"

def spawn_food():
    global food
    # Remove old food
    if food:
        food.destroy()
    
    # Find a random free cell
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in snake:
                free_cells.append((x, z))
    
    if free_cells:
        x, z = random.choice(free_cells)
        food_x = (x + 0.5) * CELL_SIZE - BOARD_OFFSET
        food_z = (z + 0.5) * CELL_SIZE - BOARD_OFFSET
        food = Entity(
            model='cube',
            color=color(1.0, 0.2, 0.2),
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=(food_x, 0.5, food_z)
        )
    else:
        # No free cells, game won
        game_over = True

def move_snake():
    global snake, food, score, speed, game_over, direction, next_direction, snake_body, snake_head
    
    if game_over:
        return
    
    # Update direction
    direction = next_direction
    
    # Get current head position
    head_x, head_z = snake[0]
    
    # Calculate new head position
    new_head_x = head_x + direction[0]
    new_head_z = head_z + direction[1]
    
    # Check wall collision
    if new_head_x < 0 or new_head_x >= GRID_SIZE or new_head_z < 0 or new_head_z >= GRID_SIZE:
        game_over = True
        return
    
    # Check self collision (exclude tail if not growing)
    will_grow = False
    if food and food.position.x == (new_head_x + 0.5) * CELL_SIZE - BOARD_OFFSET and \
       food.position.z == (new_head_z + 0.5) * CELL_SIZE - BOARD_OFFSET:
        will_grow = True
    
    if not will_grow:
        # Check if new head position is occupied by snake body (excluding tail)
        for i in range(1, len(snake)):
            if snake[i] == (new_head_x, new_head_z):
                game_over = True
                return
    
    # Move snake
    snake.insert(0, (new_head_x, new_head_z))
    
    if not will_grow:
        snake.pop()
    
    # Update snake head position
    head_x = (new_head_x + 0.5) * CELL_SIZE - BOARD_OFFSET
    head_z = (new_head_z + 0.5) * CELL_SIZE - BOARD_OFFSET
    snake_head.position = (head_x, 0.5, head_z)
    
    # Update snake body
    for i in range(1, len(snake)):
        x, z = snake[i]
        seg_x = (x + 0.5) * CELL_SIZE - BOARD_OFFSET
        seg_z = (z + 0.5) * CELL_SIZE - BOARD_OFFSET
        if i < len(snake_body):
            snake_body[i].position = (seg_x, 0.5, seg_z)
        else:
            # Create new segment
            new_seg = create_snake_segment(seg_x, seg_z, is_head=False)
            snake_body.append(new_seg)
    
    # Check if food was eaten
    if will_grow:
        score += 1
        score_label.text = f"Score: {score}"
        spawn_food()
        # Increase speed slightly
        speed = min(speed + 0.005, 0.05)
    
    # Check game over
    if game_over:
        show_game_over()

def show_game_over():
    global game_over
    game_over = True
    game_over_label.text = "Game Over! Press R to restart"
    game_over_label.visible = True

def update(dt):
    global speed, game_over
    
    if not game_over:
        # Move snake based on speed
        if not hasattr(update, 'last_move_time'):
            update.last_move_time = time()
        
        if time() - update.last_move_time >= speed:
            move_snake()
            update.last_move_time = time()
    
    # Handle restart
    if game_over and input_pressed('r'):
        reset_game()
        game_over_label.visible = False

def on_input():
    global next_direction
    
    if input_pressed('up') or input_pressed('w'):
        next_direction = (0, 1)
    elif input_pressed('down') or input_pressed('s'):
        next_direction = (0, -1)
    elif input_pressed('left') or input_pressed('a'):
        next_direction = (-1, 0)
    elif input_pressed('right') or input_pressed('d'):
        next_direction = (1, 0)

# Setup camera
camera.position = (0, 15, 15)
camera.look_at(0, 0, 0)

# Create score label
score_label = Entity(
    text='Score: 0',
    color=color(1, 1, 1),
    scale=1.5,
    position=(0, 12, 0),
    parent=camera
)

# Create game over label
game_over_label = Entity(
    text='Game Over! Press R to restart',
    color=color(1, 0, 0),
    scale=2,
    position=(0, 10, 0),
    parent=camera,
    visible=False
)

# Initialize game
reset_game()

app.run()
