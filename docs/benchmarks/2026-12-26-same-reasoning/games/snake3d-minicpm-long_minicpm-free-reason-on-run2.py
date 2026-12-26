from ursina import *
import random, time

app = Ursina()

# Constants
GRID = 20
MIN_I = 0
MAX_I = 19
MIN_J = 0
MAX_J = 19

HEAD_COLOR = color.lime
BODY_COLOR = color.white
FOOD_COLOR = color.red

def pos(i, j):
    return (i - 9.5, j - 9.5, 0)

# Global variables
body = []
direction = (1, 0)
score = 0
speed_interval = 0.12
last_move = time.time()
grow = False
game_over = False
food = None
food_pos = None
body_entities = []
score_text = None

def reset_game():
    global body, direction, score, speed_interval, last_move, grow, game_over, food, food_pos, body_entities
    # Disable old entities
    for e in body_entities:
        e.disable()
    if food is not None:
        food.disable()
    body_entities.clear()
    # Reset state
    body = [(9, 9), (10, 9)]
    direction = (1, 0)
    score = 0
    speed_interval = 0.12
    last_move = time.time()
    grow = False
    game_over = False
    # Create initial body entities
    for i, j in body:
        e = Entity(model='cube', scale=1.2 if (i, j) == body[-1] else 1, color=BODY_COLOR, position=pos(i, j))
        e.enabled = True
        body_entities.append(e)
    # Place food
    food = None
    food_pos = None
    place_food()
    # Update score text
    score_text.text = f'Score: {score}'
    update_render()

def place_food():
    global food, food_pos, game_over
    occupied = set(body)
    free_cells = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    if not free_cells:
        food = None
        food_pos = None
        game_over = True
        return False
    i, j = random.choice(free_cells)
    food_pos = (i, j)
    food = Entity(model='cube', scale=1, color=FOOD_COLOR, position=pos(i, j))
    food.enabled = True
    return True

def update_render():
    for idx, e in enumerate(body_entities):
        i, j = body[idx]
        e.position = pos(i, j)
        if idx == len(body) - 1:
            e.color = HEAD_COLOR
        else:
            e.color = BODY_COLOR

def update():
    global body, direction, score, speed_interval, last_move, grow, game_over, food, food_pos, body_entities
    if game_over:
        if held_keys['r']:
            reset_game()
        return
    # Input
    dir_input = None
    if held_keys['w'] or held_keys['up']: dir_input = (0, -1)
    if held_keys['s'] or held_keys['down']: dir_input = (0, 1)
    if held_keys['a'] or held_keys['left']: dir_input = (-1, 0)
    if held_keys['d'] or held_keys['right']: dir_input = (1, 0)
    if dir_input:
        if dir_input != (-direction[0], -direction[1]):
            direction = dir_input
    # Move
    if time.time() - last_move > speed_interval:
        last_move = time.time()
        i, j = body[-1]
        ni, nj = i + direction[0], j + direction[1]
        # Wall collision
        if ni < MIN_I or ni > MAX_I or nj < MIN_J or nj > MAX_J:
            game_over = True
            return
        # Food
        eat = False
        if food is not None and (ni, nj) == food_pos:
            eat = True
        # Self collision
        if eat:
            if (ni, nj) in body:
                game_over = True
                return
        else:
            if (ni, nj) in body[1:]:
                game_over = True
                return
        # Apply move
        if eat:
            grow = True
            score += 1
            speed_interval = max(0.05, 0.12 - 0.002 * score)
            # Remove food
            food = None
            food_pos = None
            place_food()
            if game_over:
                return
            # Add new head
            new_e = Entity(model='cube', scale=1.2, color=HEAD_COLOR, position=pos(ni, nj))
            new_e.enabled = True
            body_entities.append(new_e)
            body.append((ni, nj))
        else:
            grow = False
            # Add new head
            new_e = Entity(model='cube', scale=1.2, color=HEAD_COLOR, position=pos(ni, nj))
            new_e.enabled = True
            body_entities.append(new_e)
            body.append((ni, nj))
            # Remove tail
            tail = body_entities.pop(0)
            tail.disable()
            body.pop(0)
        update_render()

# Create floor
floor = Entity(model='plane', scale=(20.5, 20.5), color=color.dark_gray, y=-0.5)

# Create score text
score_text = Text(text='Score: 0', position=(-0.8, 0.5, 0), scale=2, color=color.white)

# Set up camera
camera.position = (15, 15, 12)
camera.look_at((0, 0, 0))
camera.fov = 80

# Initialize game
reset_game()

# Run
app.run()
