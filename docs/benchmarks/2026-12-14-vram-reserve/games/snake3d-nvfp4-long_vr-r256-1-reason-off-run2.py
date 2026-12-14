from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
INITIAL_SPEED = 0.2
SPEED_INCREMENT = 0.003
MIN_SPEED = 0.06

direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
snake_body = []
food_pos = None
score = 0
game_over = False
current_speed = INITIAL_SPEED
move_timer = 0.0
score_text = None
game_over_text = None
restart_text = None
snake_entities = []
food_entity = None
board = None
walls = []
checker_tiles = []


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wy = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wy)


def create_board():
    global board, walls, checker_tiles
    floor = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        y=0,
        color=FLOOR_COLOR,
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if (i + j) % 2 == 0:
                pos = grid_to_world(i, j)
                tile = Entity(
                    model='cube',
                    position=(pos.x, 0.06, pos.z),
                    scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                    color=color.rgb(40, 120, 40),
                    shader=lit_with_shadows_shader
                )
                checker_tiles.append(tile)

    wall_height = 1.0
    wall_thickness = 0.3
    half = GRID_SIZE * CELL_SIZE / 2

    wall_positions = [
        ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, scale in wall_positions:
        w = Entity(
            model='cube',
            position=pos,
            scale=scale,
            color=WALL_COLOR,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        walls.append(w)


def create_snake():
    global snake_body, snake_entities
    snake_entities = []
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_body = []
    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_y)
        seg = Entity(
            model='cube',
            position=pos,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=SNAKE_COLOR,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        snake_body.append((gx, start_y))
        snake_entities.append(seg)
    # Make head slightly different
    if snake_entities:
        snake_entities[0].color = color.rgb(0, 220, 0)
        snake_entities[0].scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)


def spawn_food():
    global food_pos, food_entity
    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    pos = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader,
        rotation_y=45
    )


def update_score_text():
    global score_text
    if score_text:
        score_text.text = f'Score: {score}'


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    if not game_over_text:
        game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.3, 0),
            origin=(0, 0),
            scale=3,
            color=color.red,
            font='Consolas'
        )
    if not restart_text:
        restart_text = Text(
            text='Press R to Restart',
            position=(0, 0.15, 0),
            origin=(0, 0),
            scale=2,
            color=color.white,
            font='Consolas'
        )


def restart_game():
    global direction, next_direction, snake_body, food_pos, score
    global game_over, current_speed, move_timer
    global food_entity, game_over_text, restart_text

    game_over = False
    current_speed = INITIAL_SPEED
    move_timer = 0.0
    score = 0
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    for e in snake_entities:
        if e:
            destroy(e)
    snake_entities = []
    snake_body = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

    create_snake()
    spawn_food()
    update_score_text()


def move_snake():
    global direction, next_direction, snake_body, snake_entities
    global food_pos, score, current_speed, food_entity

    direction = next_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + int(direction.x)
    new_y = head_y + int(direction.z)

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if (new_x, new_y) in snake_body:
        end_game()
        return

    # Move snake: insert new head
    snake_body.insert(0, (new_x, new_y))

    # Check food
    ate = False
    if (new_x, new_y) == food_pos:
        score += 1
        ate = True
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        update_score_text()

    if not ate:
        snake_body.pop()

    # Update visuals
    for e in snake_entities:
        if e:
            destroy(e)
    snake_entities = []

    for i, (gx, gy) in enumerate(snake_body):
        pos = grid_to_world(gx, gy)
        if i == 0:
            seg = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95),
                color=color.rgb(0, 220, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
        else:
            shade = max(100, 200 - i * 5)
            seg = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, shade, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
        snake_entities.append(seg)

    if ate:
        spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global move_timer, food_entity

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    # Rotate food for visual effect
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt


# Setup
create_board()

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)

create_snake()
spawn_food()

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    origin=(0, 0),
    scale=2,
    color=color.white,
    font='Consolas'
)

app.run()
