from ursina import *
import random

app = Ursina()
window.size = (1280, 720)
window.title = "3D Snake"

GRID_SIZE = 20
HEAD_COLOR = Color(0.05, 0.65, 0.15)
BODY_COLOR = Color(0.35, 0.9, 0.45)
FOOD_COLOR = Color(1.0, 0.15, 0.15)
TILE_COLOR_1 = Color(0.14, 0.28, 0.16)
TILE_COLOR_2 = Color(0.20, 0.36, 0.22)
WALL_COLOR = Color(0.75, 0.75, 0.8)

snake = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = None
score = 0
game_over = False
step_timer = 0.0
step_interval = 0.16
snake_entities = []


def grid_to_world(pos):
    x, z = pos
    return vec3(x - (GRID_SIZE - 1) / 2, 0.5, z - (GRID_SIZE - 1) / 2)


def try_set_direction(new_direction):
    global pending_direction
    if new_direction == (-direction[0], -direction[1]):
        return
    if new_direction == direction:
        return
    pending_direction = new_direction


def spawn_food():
    global food_pos
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    food_entity.position = grid_to_world(food_pos)


def do_game_over():
    global game_over
    game_over = True
    game_over_text.text = f"Game Over!\nScore: {score}\nPress R to restart"
    game_over_text.visible = True


def move_snake():
    global direction, pending_direction, score, step_interval
    direction = pending_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        do_game_over()
        return

    eating = new_head == food_pos
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        do_game_over()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        step_interval = max(0.07, step_interval - 0.006)
        score_text.text = f"Score: {score}"
        speed_text.text = f"Speed: {0.16 / step_interval:.2f}x"
        head_entity = Entity(
            model="cube",
            position=grid_to_world(new_head),
            scale=0.85,
            color=HEAD_COLOR,
        )
        snake_entities.insert(0, head_entity)
        spawn_food()
    else:
        snake.pop()
        tail_entity = snake_entities.pop()
        snake_entities.insert(0, tail_entity)

    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = HEAD_COLOR if i == 0 else BODY_COLOR


def reset_game():
    global snake, direction, pending_direction, score, game_over, step_timer, step_interval, snake_entities
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    step_interval = 0.16

    for i, pos in enumerate(snake):
        entity = Entity(
            model="cube",
            position=grid_to_world(pos),
            scale=0.85,
            color=HEAD_COLOR if i == 0 else BODY_COLOR,
        )
        snake_entities.append(entity)

    spawn_food()
    score_text.text = "Score: 0"
    speed_text.text = "Speed: 1.00x"
    game_over_text.visible = False


# Board tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = TILE_COLOR_1 if (x + z) % 2 == 0 else TILE_COLOR_2
        Entity(
            model="cube",
            position=vec3(x - (GRID_SIZE - 1) / 2, -0.1, z - (GRID_SIZE - 1) / 2),
            scale=(1, 0.2, 1),
            color=tile_color,
        )

# Walls
Entity(model="cube", position=vec3(0, 0.5, -10.5), scale=(22, 1, 1), color=WALL_COLOR)
Entity(model="cube", position=vec3(0, 0.5, 10.5), scale=(22, 1, 1), color=WALL_COLOR)
Entity(model="cube", position=vec3(-10.5, 0.5, 0), scale=(1, 1, 22), color=WALL_COLOR)
Entity(model="cube", position=vec3(10.5, 0.5, 0), scale=(1, 1, 22), color=WALL_COLOR)

# Camera looking down at an angle
camera.position = vec3(0, 25, 16)
try:
    camera.look_at(vec3(0, 0, 0))
except Exception:
    camera.rotation = vec3(55, 0, 0)

# HUD
score_text = Text(
    text="Score: 0",
    position=window.center + vec2(-0.44, 0.45),
    scale=2,
    origin=(-1, 1),
)
speed_text = Text(
    text="Speed: 1.00x",
    position=window.center + vec2(-0.44, 0.38),
    scale=1.5,
    origin=(-1, 1),
)
game_over_text = Text(text="", position=window.center, scale=3, origin=(0, 0))
game_over_text.visible = False
info_text = Text(
    text="WASD / Arrow keys to move",
    position=window.center + vec2(0, -0.45),
    scale=1.5,
    origin=(0, -1),
)

food_entity = Entity(model="cube", position=vec3(0, 0.5, 0), scale=0.75, color=FOOD_COLOR)

reset_game()


def update():
    global step_timer
    if game_over:
        return
    food_entity.rotation_y += 120 * time.dt
    step_timer += time.dt
    if step_timer >= step_interval:
        step_timer = 0.0
        move_snake()


def input(key):
    if game_over:
        if key in ("r", "R"):
            reset_game()
        return
    if key in ("up arrow", "w", "W"):
        try_set_direction((0, -1))
    elif key in ("down arrow", "s", "S"):
        try_set_direction((0, 1))
    elif key in ("left arrow", "a", "A"):
        try_set_direction((-1, 0))
    elif key in ("right arrow", "d", "D"):
        try_set_direction((1, 0))


app.run()
