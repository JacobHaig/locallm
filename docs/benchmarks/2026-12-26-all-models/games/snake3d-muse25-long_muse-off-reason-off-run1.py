import random
from ursina import *

GRID = 20
CELL = 1.0
OFFSET = -(GRID * CELL) / 2.0 + CELL / 2.0

app = Ursina()

# Camera looking down at an angle
camera.position = Vec3(0, 22, 14)
camera.rotation = Vec3(-55, 0, 0)
camera.fov = 55

# Board
board = Entity(
    parent=scene,
    position=Vec3(OFFSET - CELL / 2.0, -0.5, OFFSET - CELL / 2.0),
    scale=Vec3(GRID * CELL, 1, GRID * CELL),
    color=color.dark_gray,
    model="cube",
)

# Subtle grid tiles
tiles = []
for gx in range(GRID):
    for gz in range(GRID):
        tiles.append(Entity(
            parent=scene,
            position=Vec3(OFFSET + gx * CELL, 0.01, OFFSET + gz * CELL),
            scale=Vec3(CELL * 0.92, 0.02, CELL * 0.92),
            color=color.rgb(0.12, 0.18, 0.12) if (gx + gz) % 2 == 0 else color.rgb(0.10, 0.14, 0.10),
            model="cube",
        ))

# UI
score_text = Text(
    text="Score: 0",
    position=Vec3(-0.45, 0.45, 0),
    scale=2.2,
    origin=(-1, 1),
    color=color.white,
)
game_over_text = Text(
    text="",
    position=Vec3(0, 0.1, 0),
    scale=3.5,
    origin=(0, 0),
    color=color.red,
    background=True,
)
hint_text = Text(
    text="Arrows / WASD to move   |   R to restart",
    position=Vec3(0, -0.45, 0),
    scale=1.4,
    origin=(0, -1),
    color=color.gray,
)

food = Entity(
    parent=scene,
    model="cube",
    scale=Vec3(CELL * 0.7, CELL * 0.7, CELL * 0.7),
    color=color.red,
    collider="box",
)

snake_entities = []

snake = []
direction = Vec3(1, 0, 0)
pending_direction = Vec3(1, 0, 0)
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.25


def grid_to_world(pos):
    return Vec3(OFFSET + pos[0] * CELL, 0.5, OFFSET + pos[1] * CELL)


def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    food_pos = random.choice(free)
    food.position = grid_to_world(food_pos)


def sync_snake_entities():
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(
            parent=scene,
            model="cube",
            scale=Vec3(CELL * 0.9, CELL * 0.9, CELL * 0.9),
            color=color.lime,
            collider="box",
        ))
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, pos in enumerate(snake):
        e = snake_entities[i]
        e.position = grid_to_world(pos)
        e.color = color.green if i == 0 else color.lime


def reset_game():
    global snake, direction, pending_direction, score, game_over, move_timer, move_interval
    snake.clear()
    snake.extend([(5, 10), (4, 10), (3, 10)])
    direction = Vec3(1, 0, 0)
    pending_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = 0.25
    score_text.text = "Score: 0"
    game_over_text.text = ""
    spawn_food()
    sync_snake_entities()


def set_direction(new_dir):
    global pending_direction
    # Prevent reversing into itself
    if new_dir == -direction:
        return
    if new_dir != direction:
        pending_direction = new_dir


def do_move():
    global direction, score, game_over, move_interval
    direction = pending_direction
    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    # Wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        game_over_text.text = "GAME OVER\nPress R to restart"
        return

    eating = new_head == food_pos

    # Self collision (tail vacates when not eating)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = "GAME OVER\nPress R to restart"
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.08, 0.25 - score * 0.012)
        spawn_food()
    else:
        snake.pop()

    sync_snake_entities()


def update():
    global move_timer

    if held_keys["r"]:
        reset_game()
        return

    if game_over:
        return

    # Steering
    if held_keys["left"] or held_keys["a"]:
        set_direction(Vec3(-1, 0, 0))
    elif held_keys["right"] or held_keys["d"]:
        set_direction(Vec3(1, 0, 0))
    elif held_keys["up"] or held_keys["w"]:
        set_direction(Vec3(0, 0, -1))
    elif held_keys["down"] or held_keys["s"]:
        set_direction(Vec3(0, 0, 1))

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        do_move()


reset_game()
app.run()
