from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(40, 120, 40)
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

directions = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}

snake_entities = []
food_entity = None
snake_body = []
direction = 'right'
next_direction = 'right'
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wy = 0.5 * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, wy, wz)


def create_board():
    floor = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        y=-0.05,
        color=FLOOR_COLOR,
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )

    grid_lines = Entity(parent=floor)
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            parent=floor,
            model='cube',
            scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
            x=pos,
            y=0.01,
            color=color.rgb(60, 100, 60)
        )
        Entity(
            parent=floor,
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
            z=pos,
            y=0.01,
            color=color.rgb(60, 100, 60)
        )

    wall_height = 1.0
    wall_thickness = 0.3
    half = GRID_SIZE * CELL_SIZE / 2

    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
        y=wall_height / 2,
        z=half + wall_thickness / 2,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
        y=wall_height / 2,
        z=-half - wall_thickness / 2,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
        y=wall_height / 2,
        x=half + wall_thickness / 2,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
        y=wall_height / 2,
        x=-half - wall_thickness / 2,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader
    )


def create_snake_segment(gx, gy, is_head=False):
    pos = grid_to_world(gx, gy)
    c = color.lime if is_head else SNAKE_COLOR
    s = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        position=pos,
        scale=(s, s, s),
        color=c,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    pos = grid_to_world(fx, fy)
    food_entity = Entity(
        model='cube',
        position=pos,
        scale=(0.7, 0.7, 0.7),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45
    food_entity.food_pos = (fx, fy)


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white,
        font='Consolas'
    )


def show_game_over():
    global game_over_text, restart_text
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        origin=(0, 0),
        scale=4,
        color=color.red,
        font='Consolas'
    )
    restart_text = Text(
        text=f'Final Score: {score}\n\nPress R to restart',
        position=(0, -0.15),
        origin=(0, 0),
        scale=2.5,
        color=color.white,
        font='Consolas'
    )


def clear_game_over():
    global game_over_text, restart_text
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None


def restart_game():
    global snake_entities, snake_body, direction, next_direction
    global score, game_over, move_timer, current_speed, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_entities = []
    snake_body = []
    direction = 'right'
    next_direction = 'right'
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    clear_game_over()

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_y))
        e = create_snake_segment(gx, start_y, is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()
    update_score_text()


def check_collision(gx, gy):
    if gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE:
        return True
    if (gx, gy) in snake_body:
        return True
    return False


def move_snake():
    global direction, next_direction, score, game_over, current_speed

    direction = next_direction
    head_gx, head_gy = snake_body[0]
    d = directions[direction]
    new_gx = head_gx + int(d.x)
    new_gy = head_gy + int(d.z)

    if check_collision(new_gx, new_gy):
        game_over = True
        show_game_over()
        return

    ate = False
    if food_entity and hasattr(food_entity, 'food_pos'):
        if (new_gx, new_gy) == food_entity.food_pos:
            ate = True

    snake_body.insert(0, (new_gx, new_gy))

    new_head = create_snake_segment(new_gx, new_gy, is_head=True)
    snake_entities.insert(0, new_head)

    if len(snake_entities) > 1:
        old_head = snake_entities[1]
        old_head.color = SNAKE_COLOR
        old_head.scale = (0.85, 0.85, 0.85)

    if ate:
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        update_score_text()
        spawn_food()
    else:
        tail = snake_body.pop()
        if snake_entities:
            destroy(snake_entities[-1])
            snake_entities.pop()


def animate_food():
    global food_entity
    if food_entity and food_entity.exists():
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 * CELL_SIZE + 0.1 * abs(sin(time.time() * 3))


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        if game_over:
            restart_game()
        return

    if game_over:
        return

    if key in key_map:
        new_dir = key_map[key]
        if new_dir != opposite[direction]:
            next_direction = new_dir


def update():
    global move_timer

    if game_over:
        return

    animate_food()

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgb(100, 100, 120), intensity=0.5)

create_board()
restart_game()

app.run()
