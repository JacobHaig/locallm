from ursina import *
import random

window.title = "3D Snake"

camera.position = (0, 28, 16)
camera.fov = 55
camera.look_at(Vec3(0, 0, 0))

GRID_SIZE = 20
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

snake = []
direction = RIGHT
next_direction = RIGHT
score = 0
move_interval = 0.25
move_timer = 0.0
game_over = False
food_pos = None

snake_entities = []
food_entity = None


def world_position(x, z):
    return (x - GRID_SIZE / 2 + 0.5, 0.6, z - GRID_SIZE / 2 + 0.5)


# Board tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = color.white if (x + z) % 2 == 0 else color.gray
        Cube(
            position=(x - GRID_SIZE / 2 + 0.5, 0.1, z - GRID_SIZE / 2 + 0.5),
            scale=(1, 0.2, 1),
            color=tile_color,
        )

# Walls
Cube(position=(0, 1, -10.5), scale=(22, 2, 1), color=color.orange)
Cube(position=(0, 1, 10.5), scale=(22, 2, 1), color=color.orange)
Cube(position=(-10.5, 1, 0), scale=(1, 2, 22), color=color.orange)
Cube(position=(10.5, 1, 0), scale=(1, 2, 22), color=color.orange)

score_text = Text(
    text="Score: 0",
    position=(-0.85, 0.45),
    origin=(-1, 1),
    scale=1.5,
    parent=camera.ui,
)

game_over_text = Text(
    text="GAME OVER!\nPress R to Restart",
    position=(0, 0),
    origin=(0, 0),
    scale=2.5,
    parent=camera.ui,
)
game_over_text.enabled = False


def spawn_food():
    global food_pos, food_entity
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        food_pos = None
        if food_entity:
            food_entity.enabled = False
        return

    food_pos = random.choice(free_cells)
    pos = world_position(food_pos[0], food_pos[1])
    if food_entity is None:
        food_entity = Cube(position=pos, scale=0.6, color=color.red)
    else:
        food_entity.position = pos
        food_entity.enabled = True


def sync_snake():
    while len(snake_entities) < len(snake):
        segment = Cube(position=(0, 0.6, 0), scale=0.8, color=color.green)
        snake_entities.append(segment)

    for i, (x, z) in enumerate(snake):
        snake_entities[i].position = world_position(x, z)
        snake_entities[i].scale = 0.8
        snake_entities[i].color = color.lime if i == 0 else color.green


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True
    if snake_entities:
        snake_entities[0].color = color.red


def reset_game():
    global snake, direction, next_direction, score
    global move_interval, move_timer, game_over

    for segment in snake_entities:
        destroy(segment)
    snake_entities.clear()

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = RIGHT
    next_direction = RIGHT
    score = 0
    move_interval = 0.25
    move_timer = 0.0
    game_over = False

    score_text.text = f"Score: {score}"
    game_over_text.enabled = False

    spawn_food()
    sync_snake()


def step():
    global direction, next_direction, score, move_interval

    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        end_game()
        return

    is_food = new_head == food_pos
    body_to_check = snake if is_food else snake[:-1]

    # Self collision
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)

    if is_food:
        score += 10
        score_text.text = f"Score: {score}"
        move_interval = max(0.08, move_interval - 0.01)
        spawn_food()
    else:
        snake.pop()

    sync_snake()


def input(key):
    global next_direction

    if key in ("r", "R"):
        reset_game()
        return

    if game_over:
        return

    new_dir = None
    if key in ("up", "w"):
        new_dir = UP
    elif key in ("down", "s"):
        new_dir = DOWN
    elif key in ("left", "a"):
        new_dir = LEFT
    elif key in ("right", "d"):
        new_dir = RIGHT
    else:
        return

    # Prevent reversing
    if new_dir[0] == -next_direction[0] and new_dir[1] == -next_direction[1]:
        return

    next_direction = new_dir


def update():
    global move_timer

    if food_entity and food_entity.enabled:
        food_entity.rotation_y += time.dt * 120

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()


reset_game()
app.run()
