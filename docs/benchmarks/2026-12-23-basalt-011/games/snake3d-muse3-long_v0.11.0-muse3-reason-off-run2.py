import random
from ursina import *

GRID_SIZE = 20
CELL = 1.0
HALF = (GRID_SIZE - 1) / 2.0

app = Ursina()

# Camera looking down at an angle
camera.position = (0, 22, 14)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# Lighting
DirectionalLight().look_at(Vec3(0, 0, 0))

# Board floor
floor = Entity(
    model='plane',
    scale=(GRID_SIZE + 1, 1, GRID_SIZE + 1),
    color=color.rgb(30, 35, 45),
    position=(0, -0.5, 0),
    texture='checkerboard',
    texture_scale=(GRID_SIZE, GRID_SIZE),
)

# Border walls
wall_color = color.rgb(90, 90, 110)
for i in range(GRID_SIZE + 2):
    offset = i - (GRID_SIZE + 1) / 2.0
    Entity(model='cube', position=(offset, 0.5, -HALF - 1), scale=(1, 1, 1), color=wall_color)
    Entity(model='cube', position=(offset, 0.5, HALF + 1), scale=(1, 1, 1), color=wall_color)
    Entity(model='cube', position=(-HALF - 1, 0.5, offset), scale=(1, 1, 1), color=wall_color)
    Entity(model='cube', position=(HALF + 1, 0.5, offset), scale=(1, 1, 1), color=wall_color)

# UI
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    origin_x=-1,
    origin_y=1,
    scale=1.5,
    color=color.white,
    background=True,
)
game_over_text = Text(
    text='',
    position=(0, 0),
    origin=(0, 0),
    scale=2.5,
    color=color.red,
    background=True,
)
hint_text = Text(
    text='Arrow Keys / WASD to move  |  R to restart',
    position=(0, -0.45),
    origin=(0, 0),
    scale=1.0,
    color=color.white,
    background=True,
)

snake = []
direction = Vec2(1, 0)
next_direction = Vec2(1, 0)
food_pos = None
food_entity = None
segment_entities = []
move_timer = 0.0
move_interval = 0.35
initial_interval = 0.35
min_interval = 0.12
score = 0
game_over = False


def grid_to_world(pos):
    return Vec3(pos.x - HALF, 0.5, pos.y - HALF)


def create_segment_entity(pos, is_head=False):
    return Entity(
        model='cube',
        position=grid_to_world(pos),
        scale=0.9,
        color=color.rgb(255, 220, 80) if is_head else color.rgb(60, 200, 90),
        origin_y=0.5,
    )


def clear_segments():
    global segment_entities
    for e in segment_entities:
        destroy(e)
    segment_entities = []


def rebuild_segments():
    clear_segments()
    for i, pos in enumerate(snake):
        segment_entities.append(create_segment_entity(pos, is_head=(i == 0)))


def spawn_food():
    global food_pos, food_entity
    free_cells = [
        Vec2(x, y)
        for x in range(GRID_SIZE)
        for y in range(GRID_SIZE)
        if Vec2(x, y) not in snake
    ]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(food_pos),
        scale=0.7,
        color=color.rgb(230, 50, 50),
        origin_y=0.5,
    )


def reset_game():
    global snake, direction, next_direction, move_timer, move_interval, score, game_over
    snake = [Vec2(10, 10), Vec2(9, 10), Vec2(8, 10)]
    direction = Vec2(1, 0)
    next_direction = Vec2(1, 0)
    move_timer = 0.0
    move_interval = initial_interval
    score = 0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    rebuild_segments()
    spawn_food()


def set_direction(new_dir):
    global next_direction
    if new_dir == -direction:
        return
    if new_dir == direction:
        return
    next_direction = new_dir


def step():
    global direction, score, move_interval, game_over, move_timer

    direction = next_direction
    head = snake[0]
    new_head = Vec2(head.x + direction.x, head.y + direction.y)

    # Wall collision
    if not (0 <= new_head.x < GRID_SIZE and 0 <= new_head.y < GRID_SIZE):
        game_over = True
        game_over_text.text = 'GAME OVER!\nPress R to restart'
        return

    eating = (new_head == food_pos)

    # Self collision (tail moves away unless eating)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = 'GAME OVER!\nPress R to restart'
        return

    snake.insert(0, new_head)

    if eating:
        score += 10
        score_text.text = f'Score: {score}'
        move_interval = max(min_interval, move_interval - 0.008)
        spawn_food()
    else:
        snake.pop()

    rebuild_segments()


def input(key):
    if key == 'right' or key == 'd':
        set_direction(Vec2(1, 0))
    elif key == 'left' or key == 'a':
        set_direction(Vec2(-1, 0))
    elif key == 'up' or key == 'w':
        set_direction(Vec2(0, -1))
    elif key == 'down' or key == 's':
        set_direction(Vec2(0, 1))
    elif key == 'r':
        reset_game()


def update():
    global move_timer
    if game_over:
        return
    move_timer -= time.dt
    if move_timer <= 0:
        move_timer = move_interval
        step()
    if food_entity:
        s = 0.7 + 0.1 * sin(time * 6)
        food_entity.scale = (s, s, s)
        food_entity.rotation_y += time.dt * 120


reset_game()
app.run()
