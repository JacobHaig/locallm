from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_position = None
food_entity = None
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
score_text = None
game_over_text = None
restart_text = None
snake_body_entities = []
snake_head_entity = None
ground = None
wall_entities = []
grid_lines = []


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_board():
    global ground
    ground = Entity(
        model='cube',
        position=(0, 0, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )

    for i in range(GRID_SIZE + 1):
        offset = (i - GRID_SIZE / 2) * CELL_SIZE
        h_line = Entity(
            model='cube',
            position=(0, 0.06, offset),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
            color=color.rgb(50, 120, 50)
        )
        v_line = Entity(
            model='cube',
            position=(offset, 0.06, 0),
            scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.rgb(50, 120, 50)
        )
        grid_lines.append(h_line)
        grid_lines.append(v_line)

    wall_color = color.rgb(100, 100, 100)
    wall_height = 0.8
    half = GRID_SIZE * CELL_SIZE / 2

    walls_data = [
        ((0, wall_height / 2, half + 0.25), (GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5)),
        ((0, wall_height / 2, -half - 0.25), (GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5)),
        ((half + 0.25, wall_height / 2, 0), (0.5, wall_height, GRID_SIZE * CELL_SIZE + 1)),
        ((-half - 0.25, wall_height / 2, 0), (0.5, wall_height, GRID_SIZE * CELL_SIZE + 1)),
    ]

    for pos, sc in walls_data:
        w = Entity(
            model='cube',
            position=pos,
            scale=sc,
            color=wall_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        wall_entities.append(w)


def create_snake():
    global snake_segments, snake_head_entity, snake_body_entities
    snake_segments = []
    snake_body_entities = []

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_y))

    for i, (gx, gy) in enumerate(snake_segments):
        world_pos = grid_to_world(gx, gy)
        if i == 0:
            e = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 200, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            snake_head_entity = e
        else:
            shade = max(80, 200 - i * 15)
            e = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, shade, 0),
                shader=lit_with_shadows_shader
            )
            snake_body_entities.append(e)


def spawn_food():
    global food_position, food_entity
    occupied = set(snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    world_pos = grid_to_world(*food_position)

    if food_entity:
        destroy(food_entity)

    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


def update_food_visual():
    global food_entity
    if food_entity and food_position:
        world_pos = grid_to_world(*food_position)
        food_entity.position = world_pos


def update_score_text():
    global score_text
    if score_text:
        score_text.text = f'Score: {score}'


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.1, 0),
        scale=3,
        color=color.red,
        origin=(0, 0),
        font='Consolas'
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1, 0),
        scale=1.5,
        color=color.white,
        origin=(0, 0),
        font='Consolas'
    )


def restart_game():
    global snake_direction, next_direction, score, game_over
    global move_timer, current_speed
    global food_entity, game_over_text, restart_text

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED

    if food_entity:
        destroy(food_entity)
        food_entity = None

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []

    if snake_head_entity:
        destroy(snake_head_entity)
        snake_head_entity = None

    create_snake()
    spawn_food()
    update_score_text()


def move_snake():
    global snake_segments, snake_direction, next_direction
    global score, current_speed, food_position

    next_direction = snake_direction
    head = snake_segments[0]
    new_head = (head[0] + snake_direction.x, head[2] + snake_direction.y)

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if new_head in snake_segments:
        end_game()
        return

    # Move snake
    snake_segments.insert(0, new_head)

    # Check food
    if new_head == food_position:
        score += 1
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        update_score_text()
        spawn_food()
    else:
        snake_segments.pop()

    # Update visuals
    update_snake_visuals()


def update_snake_visuals():
    global snake_head_entity, snake_body_entities

    # Update head
    if snake_head_entity and snake_segments:
        head_world = grid_to_world(*snake_segments[0])
        snake_head_entity.position = head_world

    # Rebuild body entities
    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []

    for i in range(1, len(snake_segments)):
        gx, gy = snake_segments[i]
        world_pos = grid_to_world(gx, gy)
        shade = max(80, 200 - i * 10)
        e = Entity(
            model='cube',
            position=world_pos,
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=color.rgb(0, shade, 0),
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)


def input(key):
    global snake_direction, next_direction

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if snake_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if snake_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if snake_direction != LEFT:
            next_direction = RIGHT


def update(input):
    global move_timer, snake_direction

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        snake_direction = next_direction
        move_snake()

    # Rotate food for visual flair
    if food_entity:
        food_entity.rotation_y += 90 * time.dt


# Setup
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(yrot=30)
DirectionalLight(yrot=-60, color=color.color(0, 0, 0.5))

create_board()
create_snake()
spawn_food()

score_text = Text(
    text='Score: 0',
    position=(0, 0.45, 0),
    scale=1.5,
    color=color.white,
    origin=(0, 0),
    font='Consolas'
)

app.run()
