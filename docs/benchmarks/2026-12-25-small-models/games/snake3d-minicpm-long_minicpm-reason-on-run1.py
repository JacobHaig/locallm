from ursina import *
import random

app = Ursina()
app.title = '3D Snake'

GRID_SIZE = 20
CELL_SIZE = 1.0

# Global variables
snake = []
snake_entities = []
food = None
food_pos = None
score = 0
game_over = False
direction = 'right'
move_interval = 0.1
time_since_move = 0
score_text = None
game_over_text = None

dir_vectors = {
    'right': (1, 0),
    'left': (-1, 0),
    'up': (0, 1),
    'down': (0, -1)
}

def start_game():
    global snake, snake_entities, food, food_pos, score, game_over, direction, move_interval, time_since_move, score_text, game_over_text
    # Reset snake (head at (9,9), body extending left)
    snake = [(9, 9), (8, 9), (7, 9)]
    direction = 'right'
    score = 0
    move_interval = 0.1
    time_since_move = 0
    game_over = False
    score_text.text = f"Score: {score}"
    game_over_text.visibility = False
    
    # Clear old snake entities
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    
    # Create new snake entities
    for i, (x, y) in enumerate(snake):
        color = color.gold if i == 0 else color.lime
        entity = Entity(parent=scene, model='cube', color=color, scale=(0.9, 0.9, 0.9), position=(x, y, 0))
        snake_entities.append(entity)
    
    # Spawn food
    spawn_food()
    
    # Reset camera to a 3D top-down angle
    camera.position = Vec3(15, 15, 15)
    camera.look_at(Vec3(9.5, 9.5, 1))
    camera.rotation_y = -45
    camera.rotation_x = 20

def spawn_food():
    global food, food_pos
    # Destroy old food if exists
    if food:
        destroy(food)
    # Try to find a free cell
    for _ in range(100):
        x = random.randint(0, GRID_SIZE - 1)
        y = random.randint(0, GRID_SIZE - 1)
        if (x, y) not in snake:
            food_pos = (x, y)
            food = Entity(parent=scene, model='cube', color=color.red, scale=(0.9, 0.9, 0.9), position=food_pos)
            return
    # Fallback (should not happen)
    food_pos = (0, 0)
    food = Entity(parent=scene, model='cube', color=color.red, scale=(0.9, 0.9, 0.9), position=food_pos)

def input(key):
    global direction, game_over
    if game_over:
        if key == 'r':
            start_game()
        return
    
    if key in ('left', 'a'):
        if direction != 'right':
            direction = 'left'
    elif key in ('right', 'd'):
        if direction != 'left':
            direction = 'right'
    elif key in ('up', 'w'):
        if direction != 'down':
            direction = 'up'
    elif key in ('down', 's'):
        if direction != 'up':
            direction = 'down'

def update():
    global snake, snake_entities, food, food_pos, score, game_over, direction, move_interval, time_since_move, score_text
    time_since_move += time.dt
    
    if game_over:
        return
    
    if time_since_move >= move_interval:
        time_since_move = 0
        dx, dy = dir_vectors[direction]
        head_x, head_y = snake[0]
        new_head = (head_x + dx, head_y + dy)
        
        # Check eating
        eating = False
        if food and food_pos == new_head:
            eating = True
        
        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            game_over = True
            game_over_text.visibility = True
            return
        
        # Self collision
        collision = False
        for i, seg in enumerate(snake):
            if seg == new_head:
                if i == 0:
                    pass  # moving into own head is not possible
                elif not eating and i == len(snake) - 1:
                    # tail will move, allowed
                    pass
                else:
                    collision = True
                    break
        if collision:
            game_over = True
            game_over_text.visibility = True
            return
        
        # Move snake
        # Create new head entity
        new_head_entity = Entity(parent=scene, model='cube', color=color.gold, scale=(0.9, 0.9, 0.9), position=new_head)
        snake_entities.append(new_head_entity)
        snake.insert(0, new_head)
        
        if eating:
            score += 1
            score_text.text = f"Score: {score}"
            move_interval = max(0.05, move_interval - 0.002)
            spawn_food()
        else:
            # Remove tail
            tail_entity = snake_entities.pop()
            destroy(tail_entity)
            snake.pop()

# Create score text
score_text = Text(text="Score: 0", position=(-0.5, 0.5), scale=2, color=color.black)

# Create game over text
game_over_text = Text(text="Game Over\nPress R to restart", position=(0, 0), scale=2, color=color.red, visibility=False)

# Start game
start_game()

# Run
app.run()
