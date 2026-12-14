from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

OPPOSITE = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

snake_segments = []
snake_direction = 'right'
next_direction = 'right'
food_position = None
food_entity = None
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
score_text = None
game_over_text = None
restart_text = None
board = None
grid_lines = []
snake_entities = []
wall_entities = []


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_board():
    global board
    board = Entity(
        model='cube',
        position=(0, 0, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#2d5a27'),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    for i in range(GRID_SIZE + 1):
        offset = (i - GRID_SIZE / 2) * CELL_SIZE
        h_line = Entity(
            model='cube',
            position=(0, 0.06, offset),
            scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
            color=color.from_hex('#3a7a33')
        )
        v_line = Entity(
            model='cube',
            position=(offset, 0.06, 0),
            scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
            color=color.from_hex('#3a7a33')
        )
        grid_lines.append(h_line)
        grid_lines.append(v_line)


def create_walls():
    wall_color = color.from_hex('#8B4513')
    wall_height = 1.0
    wall_thickness = 0.3
    half = GRID_SIZE * CELL_SIZE / 2

    walls_data = [
        ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ]

    for pos, scale in walls_data:
        w = Entity(
            model='cube',
            position=pos,
            scale=scale,
            color=wall_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        wall_entities.append(w)


def create_snake():
    global snake_segments, snake_entities, snake_direction, next_direction
    snake_segments = []
    snake_entities = []

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gy = start_y
        snake_segments.append((gx, gy))
        world_pos = grid_to_world(gx, gy)
        seg_color = color.from_hex('#00cc44') if i == 0 else color.from_hex('#009933')
        seg = Entity(
            model='cube',
            position=world_pos,
            scale=(0.9, 0.9, 0.9),
            color=seg_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        snake_entities.append(seg)

    snake_direction = 'right'
    next_direction = 'right'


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
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    food_entity.rotation_y = 45


def update_score_text():
    global score_text
    if score_text:
        score_text.text = f'Score: {score}'


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.3, 0),
        origin=(0, 0),
        scale=3,
        color=color.red,
        font='Consolas'
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, 0.15, 0),
        origin=(0, 0),
        scale=2,
        color=color.white,
        font='Consolas'
    )


def restart_game():
    global score, game_over, game_over_text, restart_text, current_speed, move_timer
    global food_entity, food_position

    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_timer = 0.0

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None
    if food_entity:
        destroy(food_entity)
        food_entity = None

    for seg in snake_entities:
        destroy(seg)
    snake_entities = []
    snake_segments = []

    create_snake()
    spawn_food()
    update_score_text()


def check_collision(head):
    gx, gy = head
    if gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE:
        return True
    if head in snake_segments[1:]:
        return True
    return False


def move_snake():
    global snake_direction, next_direction, score, current_speed, food_position

    snake_direction = next_direction
    head = snake_segments[0]
    direction = Direction[snake_direction]

    new_gx = head[0] + int(direction.x)
    new_gy = head[1] + int(direction.z)

    new_head = (new_gx, new_gy)

    if check_collision(new_head):
        end_game()
        return

    snake_segments.insert(0, new_head)

    if new_head == food_position:
        score += 1
        current_speed = min(current_speed + SPEED_INCREMENT, MAX_SPEED)
        update_score_text()
        spawn_food()
    else:
        snake_segments.pop()

    for i, seg in enumerate(snake_entities):
        world_pos = grid_to_world(*snake_segments[i])
        seg.position = world_pos
        if i == 0:
            seg.color = color.from_hex('#00ff55')
        else:
            t = i / len(snake_entities)
            r = int(0 + t * 0)
            g = int(200 - t * 100)
            b = int(50 - t * 30)
            seg.color = color.rgb(r, max(0, g), max(0, b))


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != OPPOSITE['up']:
            next_direction = 'up'
    elif key in ('down arrow', 's'):
        if snake_direction != OPPOSITE['down']:
            next_direction = 'down'
    elif key in ('left arrow', 'a'):
        if snake_direction != OPPOSITE['left']:
            next_direction = 'left'
    elif key in ('right arrow', 'd'):
        if snake_direction != OPPOSITE['right']:
            next_direction = 'right'


def update(input):
    global move_timer, food_entity

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time * 3))


def setup():
    global score_text

    EditorCamera()

    camera.position = (0, 22, -18)
    camera.rotation = (50, 0, 0)
    camera.fov = 50

    DirectionalLight(
        position=(10, 20, -10),
        shadows=True,
        rotation=(50, -30, 0)
    )
    AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

    create_board()
    create_walls()
    create_snake()
    spawn_food()

    score_text = Text(
        text='Score: 0',
        position=(0, 0.92, 0),
        origin=(0, 0),
        scale=2,
        color=color.white,
        font='Consolas'
    )

    controls_text = Text(
        text='Arrow Keys / WASD to move',
        position=(-0.7, -0.9, 0),
        origin=(0, 0),
        scale=1.2,
        color=color.gray,
        font='Consolas'
    )


setup()
app.run()
