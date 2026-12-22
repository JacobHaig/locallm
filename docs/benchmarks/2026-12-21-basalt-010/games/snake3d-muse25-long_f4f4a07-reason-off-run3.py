import random
from ursina import *

GRID_SIZE = 20
CELL = 1.0
HALF = GRID_SIZE // 2

app = Ursina()

# Camera looking down at an angle
camera.position = (0, 24, 18)
camera.look_at((0, 0, 0))
camera.fov = 55

# Board floor
Entity(
    model="cube",
    scale=(GRID_SIZE * CELL + 2, 1, GRID_SIZE * CELL + 2),
    position=(0, -0.5, 0),
    color=color.dark_gray,
    collider=None,
)

# Border walls
wall_color = color.rgb(120, 120, 120)
for i in range(-HALF - 1, HALF + 2):
    Entity(model="cube", scale=(CELL, 1.2, CELL), position=(i * CELL, 0.1, -HALF - 1), color=wall_color)
    Entity(model="cube", scale=(CELL, 1.2, CELL), position=(i * CELL, 0.1, HALF + 1), color=wall_color)
for i in range(-HALF, HALF + 1):
    Entity(model="cube", scale=(CELL, 1.2, CELL), position=(-HALF - 1, 0.1, i * CELL), color=wall_color)
    Entity(model="cube", scale=(CELL, 1.2, CELL), position=(HALF + 1, 0.1, i * CELL), color=wall_color)

# UI
score_text = Text(
    text="Score: 0",
    position=(-0.42, 0.45),
    scale=2.2,
    origin=(-1, 1),
    color=color.white,
)

game_over_text = Text(
    text="",
    position=(0, 0.1),
    scale=3,
    origin=(0, 0),
    color=color.red,
    background=True,
)

hint_text = Text(
    text="Arrow Keys / WASD to move  |  R to restart",
    position=(0, -0.45),
    scale=1.2,
    origin=(0, -1),
    color=color.white,
)

# Game state
snake = []
snake_entities = []
direction = vec2(1, 0)
pending_direction = vec2(1, 0)
food = None
food_entity = None
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.25


def grid_to_world(pos):
    return vec3(pos.x * CELL, 0.5, pos.y * CELL)


def reset_game():
    global snake, direction, pending_direction, score, game_over, move_timer, move_interval
    snake = [vec2(0, 0), vec2(-1, 0), vec2(-2, 0)]
    direction = vec2(1, 0)
    pending_direction = vec2(1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = 0.25
    score_text.text = "Score: 0"
    game_over_text.text = ""
    rebuild_snake_entities()
    spawn_food()


def rebuild_snake_entities():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, pos in enumerate(snake):
        e = Entity(
            model="cube",
            scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
            position=grid_to_world(pos),
            color=color.lime if i == 0 else color.green,
        )
        snake_entities.append(e)


def spawn_food():
    global food, food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None
    free_cells = [
        vec2(x, y)
        for x in range(-HALF, HALF)
        for y in range(-HALF, HALF)
        if vec2(x, y) not in snake
    ]
    if not free_cells:
        return
    food = random.choice(free_cells)
    food_entity = Entity(
        model="cube",
        scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
        position=grid_to_world(food),
        color=color.red,
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f"GAME OVER\nScore: {score}\nPress R to restart"


def step():
    global direction, pending_direction, score, move_interval
    direction = pending_direction
    head = snake[0] + direction

    # Wall collision
    if not (-HALF <= head.x < HALF and -HALF <= head.y < HALF):
        end_game()
        return

    eating = head == food

    # Self collision (ignore tail if not eating, since tail moves)
    body_to_check = snake if eating else snake[:-1]
    if head in body_to_check:
        end_game()
        return

    snake.insert(0, head)

    if eating:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.08, 0.25 - score * 0.012)
        spawn_food()
    else:
        snake.pop()

    # Update entity positions / add new head entity if grown
    if len(snake_entities) < len(snake):
        e = Entity(
            model="cube",
            scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
            color=color.green,
        )
        snake_entities.append(e)
    elif len(snake_entities) > len(snake):
        destroy(snake_entities.pop())

    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = color.lime if i == 0 else color.green


def update():
    global move_timer, pending_direction

    if held_keys["r"]:
        reset_game()
        return

    if game_over:
        return

    # Steering - prevent reversing
    if held_keys["right"] or held_keys["d"]:
        if direction != vec2(-1, 0):
            pending_direction = vec2(1, 0)
    elif held_keys["left"] or held_keys["a"]:
        if direction != vec2(1, 0):
            pending_direction = vec2(-1, 0)
    elif held_keys["up"] or held_keys["w"]:
        if direction != vec2(0, 1):
            pending_direction = vec2(0, 1)
    elif held_keys["down"] or held_keys["s"]:
        if direction != vec2(0, -1):
            pending_direction = vec2(0, -1)

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()

    if food_entity:
        food_entity.rotation.y += time.dt * 90


reset_game()
app.run()
