import random
from ursina import *

app = Ursina(title="3D Snake", borderless=False)

GRID_SIZE = 20


def grid_to_world(pos):
    return Vector3(pos[0] - GRID_SIZE / 2 + 0.5, 0.5, pos[1] - GRID_SIZE / 2 + 0.5)


# Board base
Entity(model='cube', scale=(GRID_SIZE + 2, 0.5, GRID_SIZE + 2), position=(0, -0.25, 0), color=color.rgb(50, 50, 50))

# Checkerboard tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = color.rgb(205, 205, 205) if (x + z) % 2 == 0 else color.rgb(175, 175, 175)
        Entity(model='cube', scale=(1, 0.1, 1), position=(x - GRID_SIZE / 2 + 0.5, 0.0, z - GRID_SIZE / 2 + 0.5), color=tile_color)

# Walls
wall_color = color.rgb(80, 80, 80)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.2, 1), position=(0, 0.6, -GRID_SIZE / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.2, 1), position=(0, 0.6, GRID_SIZE / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1.2, GRID_SIZE + 2), position=(-GRID_SIZE / 2 - 0.5, 0.6, 0), color=wall_color)
Entity(model='cube', scale=(1, 1.2, GRID_SIZE + 2), position=(GRID_SIZE / 2 + 0.5, 0.6, 0), color=wall_color)

camera.position = (0, 24, -14)
camera.rotation_x = 55
camera.fov = 60

score_text = Text(text="Score: 0", x=-0.85, y=0.45, origin=(-1, 1), scale=2)
game_over_text = Text(text="GAME OVER! Press R to restart", x=0, y=0, scale=3, color=color.red)
game_over_text.visible = False

HEAD_COLOR = color.rgb(90, 230, 90)
BODY_COLOR = color.rgb(50, 180, 50)

snake_positions = []
snake_entities = []
direction = (1, 0)
direction_queue = []
food_position = None
food_entity = None
score = 0
move_interval = 0.25
move_timer = 0.0
game_over = False


def create_segment(pos):
    seg = Entity(model='cube', scale=0.9, position=grid_to_world(pos), color=HEAD_COLOR)
    snake_entities.append(seg)
    return seg


def sync_snake():
    for i, (entity, pos) in enumerate(zip(snake_entities, snake_positions)):
        entity.position = grid_to_world(pos)
        entity.color = HEAD_COLOR if i == 0 else BODY_COLOR


def spawn_food():
    global food_position, food_entity
    while True:
        candidate = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if candidate not in snake_positions:
            food_position = candidate
            break
    if food_entity:
        food_entity.destroy()
    food_entity = Entity(model='cube', scale=0.8, position=grid_to_world(food_position), color=color.red)


def reset_game():
    global snake_positions, snake_entities, direction, direction_queue
    global score, move_interval, move_timer, game_over, food_entity, food_position
    for entity in snake_entities:
        entity.destroy()
    snake_entities = []
    if food_entity:
        food_entity.destroy()
        food_entity = None
    food_position = None
    snake_positions = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    direction_queue = []
    score = 0
    move_interval = 0.25
    move_timer = 0.0
    game_over = False
    game_over_text.visible = False
    score_text.text = "Score: 0"
    for pos in snake_positions:
        create_segment(pos)
    sync_snake()
    spawn_food()


def set_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True


def move_snake():
    global direction, score, move_interval
    if direction_queue:
        direction = direction_queue.pop(0)
    new_head = (snake_positions[0][0] + direction[0], snake_positions[0][1] + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return
    will_eat = (new_head == food_position)
    if will_eat:
        if new_head in snake_positions:
            set_game_over()
            return
        snake_positions.insert(0, new_head)
        create_segment(new_head)
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.07, move_interval * 0.94)
        spawn_food()
        sync_snake()
    else:
        if new_head in snake_positions[:-1]:
            set_game_over()
            return
        snake_positions.insert(0, new_head)
        snake_positions.pop()
        sync_snake()


def input(key):
    global direction_queue
    if not isinstance(key, str):
        return
    key = key.lower()
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    key_to_dir = {
        'up': (0, -1),
        'w': (0, -1),
        'down': (0, 1),
        's': (0, 1),
        'left': (-1, 0),
        'a': (-1, 0),
        'right': (1, 0),
        'd': (1, 0),
    }
    if key in key_to_dir:
        new_dir = key_to_dir[key]
        last_dir = direction_queue[-1] if direction_queue else direction
        if new_dir != last_dir and new_dir != (-last_dir[0], -last_dir[1]):
            if len(direction_queue) < 2:
                direction_queue.append(new_dir)


def update():
    global move_timer
    if food_entity:
        food_entity.rotation_y += time.dt * 180
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        move_snake()


reset_game()
app.run()
