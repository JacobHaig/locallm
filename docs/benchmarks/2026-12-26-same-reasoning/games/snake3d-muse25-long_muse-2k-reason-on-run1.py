from ursina import *
import random

GRID_SIZE = 20
CELL_SIZE = 1.0

app = Ursina()

window.title = "3D Snake"
window.size = (1024, 768)
window.borderless = False
window.exit_button_visible = True

# Camera looking down at an angle
camera.position = Vector3(0, 20, 13)
camera.look_at(Vector3(0, 0, 0))

# Game state
snake = []
snake_entities = []
direction = Vector2(1, 0)
pending_direction = Vector2(1, 0)
food = None
food_pos = None
score = 0
playing = True
move_timer = 0.0
move_interval = 0.28

# UI
score_text = Text(
    text="Score: 0",
    position=Vector2(-0.42, 0.46),
    scale=2.2,
    color=color.white,
    origin=(-1, 0),
)

title_text = Text(
    text="SNAKE",
    position=Vector2(0.42, 0.46),
    scale=2.2,
    color=color.rgb(120, 255, 120),
    origin=(1, 0),
)

game_over_text = Text(
    text="",
    position=Vector2(0, 0.1),
    scale=3.0,
    color=color.red,
    origin=(0, 0),
)

hint_text = Text(
    text="Arrow Keys / WASD to move  |  R to restart",
    position=Vector2(0, -0.46),
    scale=1.4,
    color=color.rgb(200, 200, 200),
    origin=(0, 0),
)

speed_text = Text(
    text="",
    position=Vector2(0, -0.38),
    scale=1.2,
    color=color.yellow,
    origin=(0, 0),
)


def to_world(grid_x, grid_z):
    return Vector3(
        (grid_x - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
        0.5,
        (grid_z - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
    )


def build_board():
    # Checkerboard tiles
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            tile_color = color.rgb(46, 130, 52) if (x + z) % 2 == 0 else color.rgb(34, 100, 40)
            Entity(
                model="cube",
                position=Vector3(
                    (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
                    0,
                    (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
                ),
                scale=Vector3(CELL_SIZE, 0.2, CELL_SIZE),
                color=tile_color,
            )

    # Walls
    wall_color = color.rgb(180, 180, 180)
    wall_h = 1.0
    half = GRID_SIZE / 2 + 0.5
    length = GRID_SIZE + 2
    # North
    Entity(model="cube", position=Vector3(0, wall_h / 2, -half), scale=Vector3(length, wall_h, 1), color=wall_color)
    # South
    Entity(model="cube", position=Vector3(0, wall_h / 2, half), scale=Vector3(length, wall_h, 1), color=wall_color)
    # West
    Entity(model="cube", position=Vector3(-half, wall_h / 2, 0), scale=Vector3(1, wall_h, length), color=wall_color)
    # East
    Entity(model="cube", position=Vector3(half, wall_h / 2, 0), scale=Vector3(1, wall_h, length), color=wall_color)


def spawn_food():
    global food, food_pos
    if food is not None:
        destroy(food)
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    food = Entity(
        model="cube",
        position=to_world(food_pos[0], food_pos[1]),
        scale=Vector3(0.7, 0.7, 0.7),
        color=color.rgb(255, 50, 50),
    )


def sync_snake_visual():
    # Create / remove segment entities as needed
    while len(snake_entities) < len(snake):
        ent = Entity(
            model="cube",
            scale=Vector3(0.9, 0.9, 0.9),
            color=color.rgb(80, 220, 80),
        )
        snake_entities.append(ent)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())

    for i, (x, z) in enumerate(snake):
        ent = snake_entities[i]
        ent.position = to_world(x, z)
        if i == 0:
            ent.color = color.rgb(40, 180, 40)
            ent.scale = Vector3(0.95, 0.95, 0.95)
        else:
            ent.color = color.rgb(80, 220, 80)
            ent.scale = Vector3(0.9, 0.9, 0.9)


def reset_game():
    global snake, direction, pending_direction, score, playing, move_timer, move_interval
    snake.clear()
    for ent in snake_entities:
        destroy(ent)
    snake_entities.clear()

    # Start in the middle, moving right
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake.append((start_x, start_z))
    snake.append((start_x - 1, start_z))
    snake.append((start_x - 2, start_z))

    direction = Vector2(1, 0)
    pending_direction = Vector2(1, 0)
    score = 0
    playing = True
    move_timer = 0.0
    move_interval = 0.28

    game_over_text.text = ""
    score_text.text = "Score: 0"
    speed_text.text = ""

    sync_snake_visual()
    spawn_food()


def game_over():
    global playing
    playing = False
    game_over_text.text = f"GAME OVER!\nScore: {score}\nPress R to restart"


def step():
    global direction, pending_direction, score, move_interval

    direction = pending_direction

    head_x, head_z = snake[0]
    new_head = (
        head_x + int(direction.x),
        head_z + int(direction.y),
    )

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over()
        return

    # Self collision
    if new_head in snake:
        game_over()
        return

    snake.insert(0, new_head)

    if food_pos is not None and new_head == food_pos:
        score += 1
        score_text.text = f"Score: {score}"
        # Speed increases gradually
        move_interval = max(0.08, move_interval - 0.012)
        speed_text.text = f"Speed: {1.0 / move_interval:.1f} steps/sec"
        spawn_food()
    else:
        snake.pop()

    sync_snake_visual()


def input(key):
    global pending_direction, playing

    if key == "r" or key == "R":
        reset_game()
        return

    if not playing:
        return

    # Prevent reversing into itself
    if key in ("up", "w"):
        if direction.y != -1:
            pending_direction = Vector2(0, -1)
    elif key in ("down", "s"):
        if direction.y != 1:
            pending_direction = Vector2(0, 1)
    elif key in ("left", "a"):
        if direction.x != 1:
            pending_direction = Vector2(-1, 0)
    elif key in ("right", "d"):
        if direction.x != -1:
            pending_direction = Vector2(1, 0)


def update():
    global move_timer

    if not playing:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()


build_board()
reset_game()

app.run()
