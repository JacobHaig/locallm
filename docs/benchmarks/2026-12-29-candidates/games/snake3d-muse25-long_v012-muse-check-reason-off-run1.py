import random
from ursina import *

GRID_SIZE = 20
CELL = 1.0

app = Ursina(borderless=False)

# Camera looking down at an angle
camera.position = (0, 22, 16)
camera.rotation = (55, 0, 0)
camera.fov = 60

# Board floor
board = Entity(
    model="cube",
    scale=(GRID_SIZE * CELL + 1, 0.2, GRID_SIZE * CELL + 1),
    color=color.dark_gray,
    position=(0, -0.1, 0),
)

# Walls around the board
wall_color = color.gray
for i in range(GRID_SIZE + 2):
    offset = (GRID_SIZE * CELL) / 2 + 0.5
    # North / South
    Entity(model="cube", scale=(1, 1, 1), color=wall_color,
           position=(-offset + i, 0.5, -offset))
    Entity(model="cube", scale=(1, 1, 1), color=wall_color,
           position=(-offset + i, 0.5, offset))
    # West / East
    Entity(model="cube", scale=(1, 1, 1), color=wall_color,
           position=(-offset, 0.5, -offset + i))
    Entity(model="cube", scale=(1, 1, 1), color=wall_color,
           position=(offset, 0.5, -offset + i))

# Checkerboard cells for visual clarity
cell_entities = []
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        wx = x - (GRID_SIZE - 1) / 2.0
        wz = z - (GRID_SIZE - 1) / 2.0
        c = color.rgb(0.18, 0.22, 0.18) if (x + z) % 2 == 0 else color.rgb(0.13, 0.16, 0.13)
        cell_entities.append(Entity(
            model="cube",
            scale=(0.98, 0.1, 0.98),
            color=c,
            position=(wx, 0.05, wz),
        ))

def grid_to_world(pos):
    return (pos[0] - (GRID_SIZE - 1) / 2.0, 0.5, pos[1] - (GRID_SIZE - 1) / 2.0)

# Game state
snake = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food_entity = None
snake_entities = []
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.25

score_text = Text(
    text="Score: 0",
    position=(-0.85, 0.45, 0),
    scale=2.2,
    origin=(-1, 1),
    color=color.white,
)

game_over_text = Text(
    text="GAME OVER\nPress R to restart",
    position=(0, 0, 0),
    scale=3,
    origin=(0, 0),
    color=color.red,
    visible=False,
)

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
        model="cube",
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        position=grid_to_world(food_pos),
    )

def refresh_snake_visuals():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, pos in enumerate(snake):
        e = Entity(
            model="cube",
            scale=(0.9, 0.9, 0.9),
            color=color.lime if i == 0 else color.green,
            position=grid_to_world(pos),
        )
        snake_entities.append(e)

def reset_game():
    global snake, direction, next_direction, score, game_over, move_timer, move_interval
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = 0.25
    score_text.text = "Score: 0"
    game_over_text.visible = False
    refresh_snake_visuals()
    spawn_food()

def do_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True

def step():
    global direction, next_direction, score, move_interval
    direction = next_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        do_game_over()
        return

    # Self collision (ignore tail if not growing)
    will_eat = (new_head == food_pos)
    body_to_check = snake if will_eat else snake[:-1]
    if new_head in body_to_check:
        do_game_over()
        return

    snake.insert(0, new_head)

    if will_eat:
        score += 1
        score_text.text = f"Score: {score}"
        # Speed increases gradually
        move_interval = max(0.08, 0.25 - score * 0.012)
        spawn_food()
    else:
        snake.pop()

    refresh_snake_visuals()

def set_direction(new_dir):
    global next_direction
    # Prevent reversing into itself
    if new_dir[0] == -direction[0] and new_dir[1] == -direction[1]:
        return
    if new_dir == direction:
        return
    next_direction = new_dir

def update():
    global move_timer

    if input.pressed('r'):
        reset_game()
        return

    if game_over:
        return

    if input.pressed('up') or input.pressed('w'):
        set_direction((0, -1))
    elif input.pressed('down') or input.pressed('s'):
        set_direction((0, 1))
    elif input.pressed('left') or input.pressed('a'):
        set_direction((-1, 0))
    elif input.pressed('right') or input.pressed('d'):
        set_direction((1, 0))

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()

reset_game()
app.run()
