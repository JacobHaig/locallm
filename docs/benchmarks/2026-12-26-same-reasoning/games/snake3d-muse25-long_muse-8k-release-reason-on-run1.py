from ursina import *
import random

GRID_SIZE = 20

window.title = "3D Snake"
window.size = (1024, 768)
window.fullscreen = False

camera.position = (0, 20, 12)
camera.fov = 60
camera.look_at(Vec3(0, 0, 0))

# Board
for gx in range(GRID_SIZE):
    for gz in range(GRID_SIZE):
        tile_color = color(0.25, 0.45, 0.25) if (gx + gz) % 2 == 0 else color(0.15, 0.35, 0.15)
        Entity(
            model="cube",
            position=(gx - GRID_SIZE / 2 + 0.5, -0.1, gz - GRID_SIZE / 2 + 0.5),
            scale=(1, 0.2, 1),
            color=tile_color,
        )

score_text = Text(
    text="Score: 0",
    size=32,
    position=(-0.85, 0.9),
    origin=(-1, 1),
    color=color.white,
    always_on_top=True,
)

game_over_text = Text(
    text="",
    size=48,
    position=(0, 0),
    origin=(0, 0),
    color=color.red,
    always_on_top=True,
)

food_entity = Entity(model="cube", color=color.red, scale=(0.8, 0.8, 0.8), position=(0, 0.5, 0))

snake_entities = []
snake = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
score = 0
move_interval = 0.25
game_over = False
timer = 0.0


def grid_to_world(pos):
    return Vec3(pos[0] - GRID_SIZE / 2 + 0.5, 0.5, pos[1] - GRID_SIZE / 2 + 0.5)


def spawn_food():
    global food_pos
    while True:
        pos = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if pos not in snake:
            food_pos = pos
            break
    food_entity.position = grid_to_world(food_pos)


def reset_game():
    global snake, direction, pending_direction, score, move_interval, game_over, timer

    for entity in snake_entities:
        destroy(entity)
    snake_entities.clear()

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    move_interval = 0.25
    game_over = False
    timer = 0.0

    score_text.text = "Score: 0"
    game_over_text.text = ""

    for i, pos in enumerate(snake):
        snake_entities.append(
            Entity(
                model="cube",
                position=grid_to_world(pos),
                scale=(0.9, 0.9, 0.9),
                color=color.yellow if i == 0 else color.green,
            )
        )

    spawn_food()


def move_snake():
    global direction, pending_direction, snake, score, move_interval, game_over

    direction = pending_direction
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        game_over_text.text = "GAME OVER - Press R to Restart"
        return

    body_to_check = snake if new_head == food_pos else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = "GAME OVER - Press R to Restart"
        return

    snake.insert(0, new_head)

    if new_head == food_pos:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.08, move_interval - 0.01)
        spawn_food()
    else:
        snake.pop()

    if len(snake_entities) < len(snake):
        snake_entities.append(
            Entity(model="cube", scale=(0.9, 0.9, 0.9), color=color.green, position=grid_to_world(snake[-1]))
        )

    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = color.yellow if i == 0 else color.green


def input(key):
    global pending_direction

    k = key.lower()
    if k == "r":
        reset_game()
        return
    if game_over:
        return

    new_dir = None
    if k in ("up", "w"):
        new_dir = (0, -1)
    elif k in ("down", "s"):
        new_dir = (0, 1)
    elif k in ("left", "a"):
        new_dir = (-1, 0)
    elif k in ("right", "d"):
        new_dir = (1, 0)

    if new_dir is None:
        return
    if new_dir == (-direction[0], -direction[1]):
        return
    pending_direction = new_dir


def update():
    global timer
    if game_over:
        return
    timer += time.dt
    if timer >= move_interval:
        timer = 0
        move_snake()


reset_game()
app.run()
