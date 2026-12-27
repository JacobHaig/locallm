from ursina import *
import random

GRID_SIZE = 20

snake = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
move_interval = 0.35
timer = 0.0
game_over = False
food_pos = (0, 0)
snake_entities = []
food_entity = None
score_text = None
game_over_text = None

def grid_to_world(x, y):
    return Vec3(x - 9.5, 0.55, y - 9.5)

def spawn_food():
    global food_entity, food_pos, game_over
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free:
        game_over = True
        if game_over_text is not None:
            game_over_text.text = "YOU WIN! Press R to restart"
        return
    food_pos = random.choice(free)
    if food_entity is not None:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=grid_to_world(food_pos[0], food_pos[1]), color=color.red)

def reset_game():
    global snake, direction, pending_direction, score, move_interval, timer, game_over, snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    move_interval = 0.35
    timer = 0.0
    game_over = False
    for i, cell in enumerate(snake):
        snake_entities.append(Entity(model='cube', scale=(0.9, 0.9, 0.9), position=grid_to_world(cell[0], cell[1]), color=color.lime if i == 0 else color.green))
    spawn_food()
    if score_text is not None:
        score_text.text = f"Score: {score}"
    if game_over_text is not None:
        game_over_text.text = ""

def step():
    global direction, pending_direction, score, move_interval, game_over, snake
    if pending_direction != direction and pending_direction != (-direction[0], -direction[1]):
        direction = pending_direction
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        if game_over_text is not None:
            game_over_text.text = "GAME OVER! Press R to restart"
        return
    eating = new_head == food_pos
    if eating:
        if new_head in snake:
            game_over = True
            if game_over_text is not None:
                game_over_text.text = "GAME OVER! Press R to restart"
            return
    else:
        if new_head in snake[:-1]:
            game_over = True
            if game_over_text is not None:
                game_over_text.text = "GAME OVER! Press R to restart"
            return
    snake.insert(0, new_head)
    if eating:
        score += 1
        move_interval = max(0.12, 0.35 - score * 0.01)
        if score_text is not None:
            score_text.text = f"Score: {score}"
        spawn_food()
    else:
        snake.pop()
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.green))
    for i, cell in enumerate(snake):
        snake_entities[i].position = grid_to_world(cell[0], cell[1])
        snake_entities[i].color = color.lime if i == 0 else color.green

def update():
    global timer
    if food_entity is not None:
        food_entity.rotation_y += 90 * time.dt
    if not game_over:
        timer += time.dt
        if timer >= move_interval:
            timer = 0
            step()

def input(key):
    global pending_direction, game_over
    if key == 'r' and game_over:
        reset_game()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        pending_direction = (1, 0)

app = Ursina(title="3D Snake")

camera.position = Vec3(0, 30, 20)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

Entity(model='cube', scale=(22, 0.5, 22), position=(0, -0.25, 0), color=color.dark_gray)
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        Entity(model='cube', scale=(0.95, 0.1, 0.95), position=(x - 9.5, 0.05, y - 9.5), color=color.light_gray if (x + y) % 2 == 0 else color.gray)

Entity(model='cube', scale=(21, 1, 1), position=(0, 0.5, -10.5), color=color.orange)
Entity(model='cube', scale=(21, 1, 1), position=(0, 0.5, 10.5), color=color.orange)
Entity(model='cube', scale=(1, 1, 21), position=(-10.5, 0.5, 0), color=color.orange)
Entity(model='cube', scale=(1, 1, 21), position=(10.5, 0.5, 0), color=color.orange)

score_text = Text(text="Score: 0", position=(-0.85, 0.45, 0), scale=0.05, color=color.white)
game_over_text = Text(text="", position=(0, 0.1, 0), scale=0.08, color=color.red)
Text(text="Arrow Keys / WASD to move", position=(-0.85, 0.35, 0), scale=0.03, color=color.white)

reset_game()
app.run()
