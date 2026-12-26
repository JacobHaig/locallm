import time
import random
from ursina import *

# Constants
GRID_SIZE = 20
CELL_SIZE = 1
SPAWN_X = GRID_SIZE // 2
SPAWN_Z = GRID_SIZE // 2

# Global state
snake = []
direction = (0, 1)
score = 0
game_over = False
interval = 0.15
last_time = time.time()
food = None
food_entity = None
snake_entities = []
score_text = None
game_over_text = None

def spawn_food():
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in snake]
    if not free:
        return None
    return random.choice(free)

def start_game():
    global snake, direction, score, game_over, interval, last_time, food, food_entity, snake_entities
    snake = [(SPAWN_X, SPAWN_Z), (SPAWN_X-1, SPAWN_Z), (SPAWN_X-2, SPAWN_Z)]
    direction = (0, 1)
    score = 0
    game_over = False
    interval = 0.15
    last_time = time.time()
    food = spawn_food()
    # Destroy old entities
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    snake_entities = []
    # Create snake entities
    for i, pos in enumerate(snake):
        e = Entity(color=color.lime if i == 0 else color.white, scale=CELL_SIZE, position=(pos[0], 0.5, pos[1]))
        snake_entities.append(e)
    # Create food entity
    if food is not None:
        food_entity = Entity(color=color.red, scale=CELL_SIZE, position=(food[0], 0.5, food[1]))
    else:
        food_entity = None
    # Update score text
    if score_text:
        score_text.text = f"Score: {score}"
    if game_over_text:
        game_over_text.enabled = False

def move_snake():
    global snake, score, game_over, food, food_entity, interval
    if game_over:
        return
    dx, dz = direction
    head = snake[0]
    new_head = (head[0] + dx, head[1] + dz)
    # Wall check
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over = True
        return
    # Food check
    eat = False
    if food is not None and food == new_head:
        eat = True
        score += 1
        interval = max(0.015, 0.15 - score * 0.002)
    # Self check
    if new_head in snake:
        if not eat and new_head == snake[-1]:
            pass
        else:
            game_over = True
            return
    # Update snake
    snake.insert(0, new_head)
    if eat:
        food = spawn_food()
        if food is not None:
            if food_entity:
                food_entity.position = (food[0], 0.5, food[1])
        else:
            if food_entity:
                food_entity.visible = False
    else:
        snake.pop()
        if snake_entities:
            e = snake_entities.pop()
            destroy(e)
    if eat:
        e = Entity(color=color.lime, scale=CELL_SIZE, position=(new_head[0], 0.5, new_head[1]))
        snake_entities.insert(0, e)
    update_entities()

def update_entities():
    global food_entity, snake_entities
    # Update snake entities
    for i, e in enumerate(snake_entities):
        if i < len(snake):
            e.position = (snake[i][0], 0.5, snake[i][1])
            e.color = color.lime if i == 0 else color.white
    # Update food
    if food_entity and food is not None:
        food_entity.position = (food[0], 0.5, food[1])
        food_entity.visible = True
    else:
        if food_entity:
            food_entity.visible = False
    # Update score and game over text
    if score_text:
        score_text.text = f"Score: {score}"
    if game_over_text:
        game_over_text.enabled = game_over

def update():
    global last_time, interval
    current_time = time.time()
    if not game_over and current_time - last_time >= interval:
        last_time = current_time
        move_snake()
        update_entities()

def input(key):
    global direction, game_over
    if key == 'r':
        start_game()
    if game_over:
        return
    if key in ('left', 'a'):
        new_dir = (0, -1)
    elif key in ('right', 'd'):
        new_dir = (0, 1)
    elif key in ('up', 'w'):
        new_dir = (1, 0)
    elif key in ('down', 's'):
        new_dir = (-1, 0)
    else:
        return
    if new_dir == (-direction[0], -direction[1]):
        return
    direction = new_dir

def main():
    global score_text, game_over_text
    # Create board
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            Entity(color=color.light_gray, scale=CELL_SIZE, position=(x, 0, z))
    # Create score text
    score_text = Text(text="Score: 0", position=(-0.8, 0.5), scale=2, color=color.black)
    # Create game over text
    game_over_text = Text(text="GAME OVER\nPress R to restart", position=(0, 0), scale=2, color=color.red, enabled=False)
    # Start game
    start_game()
    # Camera setup
    camera.position = (15, 10, 15)
    camera.rotation_y = 45
    camera.rotation_x = -15
    # Run Ursina
    app = Ursina()

if __name__ == "__main__":
    main()
