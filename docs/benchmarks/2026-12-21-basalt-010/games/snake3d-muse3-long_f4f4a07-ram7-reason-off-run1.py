import random
from ursina import *

GRID_SIZE = 20
CELL_SIZE = 1.0
START_LENGTH = 3
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07
SPEEDUP = 0.003

app = Ursina()

# Camera looking down at an angle at the board center
camera.position = (0, 22, 14)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# Lighting
DirectionalLight().look_at(Vec3(0, 0, 0))

# Board base
board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 1.2, 0.4, GRID_SIZE * CELL_SIZE + 1.2),
    position=(0, -0.3, 0),
    color=color.dark_gray,
    texture='checkerboard',
    texture_scale=(GRID_SIZE, GRID_SIZE),
)

# Grid lines / cells
cell_entities = []
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        wx = x - GRID_SIZE / 2 + 0.5
        wz = z - GRID_SIZE / 2 + 0.5
        c = Entity(
            model='cube',
            scale=(0.92, 0.12, 0.92),
            position=(wx, 0.0, wz),
            color=color.light_gray if (x + z) % 2 == 0 else color.gray,
        )
        cell_entities.append(c)

# Border walls (visual)
wall_color = color.orange
for i in range(GRID_SIZE + 1):
    offset = i - GRID_SIZE / 2
    Entity(model='cube', scale=(CELL_SIZE, 1.0, 0.5), position=(offset, 0.5, -GRID_SIZE / 2 - 0.25), color=wall_color)
    Entity(model='cube', scale=(CELL_SIZE, 1.0, 0.5), position=(offset, 0.5, GRID_SIZE / 2 + 0.25), color=wall_color)
    Entity(model='cube', scale=(0.5, 1.0, CELL_SIZE), position=(-GRID_SIZE / 2 - 0.25, 0.5, offset), color=wall_color)
    Entity(model='cube', scale=(0.5, 1.0, CELL_SIZE), position=(GRID_SIZE / 2 + 0.25, 0.5, offset), color=wall_color)

def grid_to_world(pos):
    x, z = pos
    return Vec3(x - GRID_SIZE / 2 + 0.5, 0.55, z - GRID_SIZE / 2 + 0.5)

# Game state
snake = []
snake_entities = []
direction = Vec2(1, 0)  # x, z
next_direction = Vec2(1, 0)
food_pos = None
food_entity = None
score = 0
move_interval = START_INTERVAL
timer = 0.0
game_over = False
started = False

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    origin_x=-1,
    origin_y=1,
    scale=1.4,
    color=color.white,
    background=True,
)

title_text = Text(
    text='SNAKE  -  Arrow Keys / WASD to move',
    position=(0, 0.45),
    origin=(0, 1),
    scale=1.0,
    color=color.white,
    background=True,
)

message_text = Text(
    text='',
    position=(0, 0),
    origin=(0, 0),
    scale=2.0,
    color=color.red,
    background=True,
)

def create_snake_segment(pos, is_head=False):
    e = Entity(
        model='cube',
        scale=(0.85, 0.85, 0.85),
        position=grid_to_world(pos),
        color=color.lime if is_head else color.green,
        highlight_color=color.white,
    )
    return e

def reset_game():
    global snake, snake_entities, direction, next_direction, food_pos, food_entity
    global score, move_interval, timer, game_over, started

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake = []
    snake_entities = []
    direction = Vec2(1, 0)
    next_direction = Vec2(1, 0)
    score = 0
    move_interval = START_INTERVAL
    timer = 0.0
    game_over = False
    started = True

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(START_LENGTH):
        pos = (start_x - i, start_z)
        snake.append(pos)
        snake_entities.append(create_snake_segment(pos, is_head=(i == 0)))

    spawn_food()
    update_score_text()
    message_text.text = ''

def spawn_food():
    global food_pos, food_entity
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        end_game(win=True)
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=grid_to_world(food_pos),
        color=color.red,
        highlight_color=color.white,
    )

def update_score_text():
    score_text.text = f'Score: {score}'

def end_game(win=False):
    global game_over
    game_over = True
    if win:
        message_text.text = 'YOU WIN! Press R to restart'
        message_text.color = color.lime
    else:
        message_text.text = 'GAME OVER! Press R to restart'
        message_text.color = color.red

def step_snake():
    global direction, next_direction, score, move_interval

    if game_over:
        return

    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + int(direction.x), head_z + int(direction.y))

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        end_game()
        return

    eating = (new_head == food_pos)

    # Self collision (ignore tail if not eating, since tail moves away)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)

    if eating:
        score += 10
        move_interval = max(MIN_INTERVAL, move_interval - SPEEDUP)
        update_score_text()
        # Grow: add new segment at head position, then refresh all
        snake_entities.insert(0, create_snake_segment(new_head, is_head=True))
        spawn_food()
    else:
        snake.pop()
        # Move existing entities instead of recreating
        # Shift entities: last entity becomes head, others follow
        last_entity = snake_entities.pop()
        last_entity.position = grid_to_world(new_head)
        last_entity.color = color.lime
        snake_entities.insert(0, last_entity)
        # Update colors: head lime, rest green
        for i, e in enumerate(snake_entities):
            e.color = color.lime if i == 0 else color.green
        return

    # When eating, refresh positions/colors for all segments
    for i, pos in enumerate(snake):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(pos)
            snake_entities[i].color = color.lime if i == 0 else color.green

def set_direction(new_dir):
    global next_direction
    if game_over:
        return
    # Prevent reversing into itself
    if new_dir == -direction and len(snake) > 1:
        return
    next_direction = new_dir

def input(key):
    global game_over
    if key == 'r' or key == 'R':
        reset_game()
        return
    if game_over:
        return
    if key in ('right', 'd'):
        set_direction(Vec2(1, 0))
    elif key in ('left', 'a'):
        set_direction(Vec2(-1, 0))
    elif key in ('up', 'w'):
        set_direction(Vec2(0, -1))
    elif key in ('down', 's'):
        set_direction(Vec2(0, 1))

def update():
    global timer
    if food_entity:
        food_entity.rotation_y += time.dt * 120
        food_entity.position.y = 0.55 + sin(time * 4) * 0.08
    if game_over or not started:
        return
    timer += time.dt
    if timer >= move_interval:
        timer = 0.0
        step_snake()

reset_game()
app.run()
