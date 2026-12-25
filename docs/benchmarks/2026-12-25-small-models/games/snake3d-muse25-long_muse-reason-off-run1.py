from ursina import *
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
OFFSET = -(GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2  # -9.5

app = Ursina()

# Camera looking down at an angle
camera.position = (0, 22, 14)
camera.rotation = (55, 0, 0)
camera.fov = 60

# Board base
board = Entity(
    parent=scene,
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE + 1, 1, GRID_SIZE * CELL_SIZE + 1),
    color=color.dark_gray,
    model="cube",
)

# Border walls
wall_color = color.rgb(0.35, 0.35, 0.4)
for i in range(GRID_SIZE + 2):
    # North / South
    Entity(parent=scene, position=(-GRID_SIZE / 2 + i - 0.5, 0.5, -GRID_SIZE / 2 - 0.5), scale=(1, 1, 1), color=wall_color, model="cube")
    Entity(parent=scene, position=(-GRID_SIZE / 2 + i - 0.5, 0.5, GRID_SIZE / 2 + 0.5), scale=(1, 1, 1), color=wall_color, model="cube")
    # West / East
    Entity(parent=scene, position=(-GRID_SIZE / 2 - 0.5, 0.5, -GRID_SIZE / 2 + i - 0.5), scale=(1, 1, 1), color=wall_color, model="cube")
    Entity(parent=scene, position=(GRID_SIZE / 2 + 0.5, 0.5, -GRID_SIZE / 2 + i - 0.5), scale=(1, 1, 1), color=wall_color, model="cube")

# Grid dots / tiles (subtle)
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        Entity(
            parent=scene,
            position=(OFFSET + x * CELL_SIZE, 0.01, OFFSET + z * CELL_SIZE),
            scale=(0.9, 0.02, 0.9),
            color=color.rgb(0.18, 0.18, 0.2) if (x + z) % 2 == 0 else color.rgb(0.22, 0.22, 0.25),
            model="cube",
        )

def grid_to_world(pos):
    return Vector3(OFFSET + pos[0] * CELL_SIZE, 0.5, OFFSET + pos[1] * CELL_SIZE)

# Game state
snake = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
food_entity = None
snake_entities = []
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.30
MIN_INTERVAL = 0.08

score_text = Text(
    text="Score: 0",
    position=(-0.85, 0.9),
    scale=2.2,
    origin=(-1, 1),
    color=color.white,
)

game_over_text = Text(
    text="",
    position=(0, 0),
    scale=3,
    origin=(0, 0),
    color=color.red,
    background=True,
)

hint_text = Text(
    text="Arrow Keys / WASD to move  |  R to restart",
    position=(0, -0.9),
    scale=1.2,
    origin=(0, -1),
    color=color.white,
)

def create_snake_segment(pos, is_head=False):
    e = Entity(
        parent=scene,
        position=grid_to_world(pos),
        scale=(0.9, 0.9, 0.9),
        color=color.lime if not is_head else color.rgb(0.4, 1.0, 0.4),
        model="cube",
    )
    return e

def spawn_food():
    global food_pos, food_entity
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        parent=scene,
        position=grid_to_world(food_pos),
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        model="cube",
    )

def reset_game():
    global snake, direction, pending_direction, score, game_over, move_timer, move_interval
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    if food_entity:
        destroy(food_entity)
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = 0.30
    for i, pos in enumerate(snake):
        snake_entities.append(create_snake_segment(pos, is_head=(i == 0)))
    spawn_food()
    score_text.text = "Score: 0"
    game_over_text.text = ""

def set_direction(new_dir):
    global pending_direction
    # Prevent reversing into itself
    if new_dir[0] == -direction[0] and new_dir[1] == -direction[1]:
        return
    pending_direction = new_dir

def step_snake():
    global direction, snake, score, move_interval, game_over
    direction = pending_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over = True
        game_over_text.text = "GAME OVER\nPress R to restart"
        return

    eating = (new_head == food_pos)

    # Self collision (tail moves away if not eating)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = "GAME OVER\nPress R to restart"
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(MIN_INTERVAL, move_interval - 0.008)
        snake_entities.append(create_snake_segment(new_head, is_head=False))
        spawn_food()
    else:
        snake.pop()
        # Reuse last entity for the new head position (shift visuals)
        # Move all entities to match snake positions
        pass

    # Sync visuals
    # Ensure entity count matches snake length
    while len(snake_entities) < len(snake):
        snake_entities.append(create_snake_segment(snake[-1], is_head=False))
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())

    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = color.rgb(0.4, 1.0, 0.4) if i == 0 else color.lime

def input(key):
    if key == "r":
        reset_game()
        return
    if game_over:
        return
    if key in ("right", "d"):
        set_direction((1, 0))
    elif key in ("left", "a"):
        set_direction((-1, 0))
    elif key in ("up", "w"):
        set_direction((0, -1))
    elif key in ("down", "s"):
        set_direction((0, 1))

def update():
    global move_timer
    if food_entity:
        food_entity.rotation.y += 120 * time.dt
        food_entity.position.y = 0.5 + sin(time.dt * 0 + time.time() * 3) * 0.05 if hasattr(time, "time") else 0.5
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step_snake()

reset_game()
app.run()
