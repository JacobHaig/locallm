from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    (0, 0, 1): (0, 0, -1),
    (0, 0, -1): (0, 0, 1),
    (-1, 0, 0): (1, 0, 0),
    (1, 0, 0): (-1, 0, 0),
}

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0
board_center_offset = (GRID_SIZE * CELL_SIZE) / 2 - CELL_SIZE / 2


def grid_to_world(gx, gz):
    wx = gx * CELL_SIZE - board_center_offset
    wz = gz * CELL_SIZE - board_center_offset
    return Vec3(wx, 0.5, wz)


def create_board():
    board = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.rgb(34, 100, 34),
        shader=lit_with_shadows_shader,
        receive_cullback=True
    )
    for i in range(GRID_SIZE + 1):
        pos = i * CELL_SIZE - board_center_offset - CELL_SIZE / 2
        Entity(
            model='cube',
            scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
            position=(pos, 0.01, 0),
            color=color.rgb(50, 130, 50)
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
            position=(0, 0.01, pos),
            color=color.rgb(50, 130, 50)
        )
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if (i + j) % 2 == 0:
                wx, _, wz = grid_to_world(i, j)
                Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                    position=(wx, 0.02, wz),
                    color=color.rgb(40, 110, 40)
                )


def create_walls():
    wall_height = 1.0
    wall_thickness = 0.3
    half = GRID_SIZE * CELL_SIZE / 2
    wall_color = color.rgb(80, 80, 80)

    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
        position=(0, wall_height / 2, half + wall_thickness / 2),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
        position=(0, wall_height / 2, -half - wall_thickness / 2),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
        position=(half + wall_thickness / 2, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
        position=(-half - wall_thickness / 2, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=pos,
            color=color.lime if i == 0 else color.green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
        food_entity = None

    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    pos = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(pos.x, 0.6, pos.z),
        color=color.red,
        shader=lit_with_shadows_shader
    )


score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.yellow
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=3,
    color=color.red,
    anchor='center'
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    scale=2,
    color=color.white,
    anchor='center'
)


def update_score():
    global score
    score_text.text = f'Score: {score}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg['entity'].color = color.rgb(150, 50, 50)


def restart_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, current_speed, move_timer
    global food_entity, food_position

    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    food_entity = None
    food_position = None

    game_over_text.text = ''
    restart_text.text = ''

    update_score()
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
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


def move_snake():
    global snake_direction, next_direction, current_speed, food_position

    snake_direction = next_direction

    head = snake_segments[0]
    head_gx, head_gz = head['grid']
    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    new_grid = (new_gx, new_gz)

    for seg in snake_segments:
        if seg['grid'] == new_grid:
            end_game()
            return

    ate = (new_grid == food_position)

    if not ate:
        tail = snake_segments.pop()
        destroy(tail['entity'])

    new_pos = grid_to_world(new_gx, new_gz)
    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=new_pos,
        color=color.lime,
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, {'entity': new_seg, 'grid': new_grid})

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg['entity'].color = color.lime
        else:
            t = i / max(len(snake_segments) - 1, 1)
            r = int(50 + 50 * t)
            g = int(200 - 100 * t)
            b = int(50 - 30 * t)
            seg['entity'].color = color.rgb(r, g, max(b, 0))

    if ate:
        score += 1
        update_score()
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {current_speed:.1f}'
        spawn_food()


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.6 + 0.1 * sin(time.time() * 3)


camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.3)

create_board()
create_walls()
create_snake()
spawn_food()

app.run()
