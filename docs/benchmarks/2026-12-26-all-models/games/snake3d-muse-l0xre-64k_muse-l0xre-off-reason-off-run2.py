from ursina import Ursina, Entity, Text, camera, Vec3, color, application
import random

GRID = 20
CELL = 1.0
OFFSET = (GRID - 1) / 2.0  # 9.5

app = Ursina(title="3D Snake")

# Camera looking down at an angle
camera.position = Vec3(0, 28, -18)
camera.look_at(Vec3(0, 0, 0))

# Board
board = Entity(
    model="plane",
    scale=(GRID * CELL, 1, GRID * CELL),
    position=Vec3(0, -0.5, 0),
    color=color.dark_green,
    texture="checkerboard",
)

# Border walls (visual)
wall_thickness = 1.0
wall_height = 1.0
walls = []
for i in range(4):
    if i == 0:  # north
        pos = Vec3(0, wall_height / 2, -GRID / 2 - wall_thickness / 2)
        scale = Vec3(GRID + 2 * wall_thickness, wall_height, wall_thickness)
    elif i == 1:  # south
        pos = Vec3(0, wall_height / 2, GRID / 2 + wall_thickness / 2)
        scale = Vec3(GRID + 2 * wall_thickness, wall_height, wall_thickness)
    elif i == 2:  # west
        pos = Vec3(-GRID / 2 - wall_thickness / 2, wall_height / 2, 0)
        scale = Vec3(wall_thickness, wall_height, GRID)
    else:  # east
        pos = Vec3(GRID / 2 + wall_thickness / 2, wall_height / 2, 0)
        scale = Vec3(wall_thickness, wall_height, GRID)
    walls.append(Entity(model="cube", position=pos, scale=scale, color=color.gray))

# Grid lines
for i in range(GRID + 1):
    Entity(
        model="plane",
        scale=(GRID * CELL, 1, 0.05),
        position=Vec3(0, 0.01, -OFFSET + i * CELL),
        color=color.white,
        transparency=0.35,
    )
    Entity(
        model="plane",
        scale=(0.05, 1, GRID * CELL),
        position=Vec3(-OFFSET + i * CELL, 0.01, 0),
        color=color.white,
        transparency=0.35,
    )

def grid_to_world(x, z):
    return Vec3(x - OFFSET, 0.5, z - OFFSET)

# Game state
snake = []  # list of (x, z), head first
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
step_timer = 0.0
step_interval = 0.35
food_pos = None

snake_entities = []
food_entity = None

score_text = Text(text="Score: 0", position=(0.5, 0.92), scale=1.6, color=color.white)
game_over_text = Text(
    text="GAME OVER\nPress R to restart",
    position=(0.5, 0.5),
    scale=2.0,
    color=color.red,
    visible=False,
)
info_text = Text(
    text="Arrow Keys / WASD to move  |  R to restart",
    position=(0.5, 0.08),
    scale=1.0,
    color=color.white,
)

def spawn_food():
    global food_pos
    free_cells = [
        (x, z)
        for x in range(GRID)
        for z in range(GRID)
        if (x, z) not in snake
    ]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    global food_entity
    if food_entity is None:
        food_entity = Entity(
            model="cube",
            scale=(0.8, 0.8, 0.8),
            color=color.red,
            position=grid_to_world(*food_pos),
        )
    else:
        food_entity.position = grid_to_world(*food_pos)
        food_entity.color = color.red

def reset_game():
    global snake, direction, next_direction, score, game_over, step_timer, step_interval
    global snake_entities
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    step_interval = 0.35
    score_text.text = "Score: 0"
    game_over_text.visible = False

    for e in snake_entities:
        e.remove()
    snake_entities = []
    for i, pos in enumerate(snake):
        e = Entity(
            model="cube",
            scale=(0.9, 0.9, 0.9),
            position=grid_to_world(*pos),
            color=color.lime if i == 0 else color.green,
        )
        snake_entities.append(e)
    spawn_food()

def update_snake_visuals():
    # Remove extra entities if needed
    while len(snake_entities) < len(snake):
        e = Entity(
            model="cube",
            scale=(0.9, 0.9, 0.9),
            color=color.green,
        )
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().remove()
    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(*pos)
        snake_entities[i].color = color.lime if i == 0 else color.green

def step():
    global direction, score, game_over, step_interval, food_pos
    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        game_over_text.visible = True
        return

    eating = new_head == food_pos
    # Self collision (exclude tail if not eating, since tail will move)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.visible = True
        return

    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f"Score: {score}"
        step_interval = max(0.12, 0.35 - score * 0.012)
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()

def input(key):
    global next_direction, game_over
    if key == "r":
        reset_game()
        return
    if game_over:
        return
    if key in ("up", "w"):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ("down", "s"):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ("left", "a"):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ("right", "d"):
        if direction != (-1, 0):
            next_direction = (1, 0)

def update():
    global step_timer
    if game_over:
        return
    step_timer += application.dt
    if step_timer >= step_interval:
        step_timer = 0.0
        step()

reset_game()
app.run()
