from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity()
Direction.value = (1, 0)

snake_body = []
snake_direction = [1, 0]
next_direction = [1, 0]
food = None
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0
snake_meshes = []
food_entity = None
ground = None
walls = []
score_text = None
game_over_text = None
restart_text = None
board_entities = []


def grid_to_world(x, y):
    wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def create_board():
    for e in board_entities:
        destroy(e)
    board_entities.clear()

    floor = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, 0, 0),
        color=color.color(40, 40, 40),
        shader=lit_with_shadows_shader,
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE)
    )
    board_entities.append(floor)

    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        h_line = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.03),
            position=(0, 0.06, pos),
            color=color.color(60, 30, 60)
        )
        v_line = Entity(
            model='cube',
            scale=(0.03, 0.05, GRID_SIZE * CELL_SIZE),
            position=(pos, 0.06, 0),
            color=color.color(60, 30, 60)
        )
        board_entities.append(h_line)
        board_entities.append(v_line)

    wall_color = color.color(80, 60, 80)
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
            color=wall_color,
            shader=lit_with_shadows_shader
        )
        board_entities.append(w)


def create_snake_segment(grid_x, grid_y, is_head=False):
    world_pos = grid_to_world(grid_x, grid_y)
    if is_head:
        seg = Entity(
            model='cube',
            position=world_pos,
            scale=(0.9, 0.9, 0.9),
            color=color.color(120, 80, 30),
            shader=lit_with_shadows_shader
        )
    else:
        seg = Entity(
            model='cube',
            position=world_pos,
            scale=(0.85, 0.85, 0.85),
            color=color.color(120, 70, 25),
            shader=lit_with_shadows_shader
        )
    return seg


def create_food_entity(grid_x, grid_y):
    global food_entity
    if food_entity:
        destroy(food_entity)
    world_pos = grid_to_world(grid_x, grid_y)
    world_pos = Vec3(world_pos.x, 0.6, world_pos.z)
    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def spawn_food():
    global food, food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if free_cells:
        food = random.choice(free_cells)
        create_food_entity(food[0], food[1])
    else:
        end_game()


def create_ui():
    global score_text, game_over_text, restart_text
    if score_text:
        destroy(score_text)
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)

    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white
    )
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        scale=3,
        color=color.red,
        origin=(0, 0),
        enabled=False
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        scale=1.5,
        color=color.white,
        origin=(0, 0),
        enabled=False
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global snake_body, snake_direction, next_direction, food, food_entity
    global score, game_over, speed, move_timer
    global snake_meshes

    for m in snake_meshes:
        destroy(m)
    snake_meshes.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    snake_direction = [1, 0]
    next_direction = [1, 0]
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_body.append((start_x - i, start_y))

    for i, (gx, gy) in enumerate(snake_body):
        seg = create_snake_segment(gx, gy, is_head=(i == 0))
        snake_meshes.append(seg)

    spawn_food()
    create_ui()
    score_text.text = f'Score: {score}'


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != [0, 1]:
            next_direction = [0, -1]
    elif key in ('down arrow', 's'):
        if snake_direction != [0, -1]:
            next_direction = [0, 1]
    elif key in ('left arrow', 'a'):
        if snake_direction != [1, 0]:
            next_direction = [-1, 0]
    elif key in ('right arrow', 'd'):
        if snake_direction != [-1, 0]:
            next_direction = [1, 0]


def update(input_dt):
    global snake_body, snake_direction, next_direction
    global food, score, game_over, speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0

    snake_direction = list(next_direction)

    head_x, head_y = snake_body[0]
    new_x = head_x + snake_direction[0]
    new_y = head_y + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))

    ate = False
    if food and (new_x, new_y) == food:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)

    if not ate:
        snake_body.pop()

    for i, mesh in enumerate(snake_meshes):
        destroy(mesh)
    snake_meshes.clear()

    for i, (gx, gy) in enumerate(snake_body):
        seg = create_snake_segment(gx, gy, is_head=(i == 0))
        snake_meshes.append(seg)

    if ate:
        spawn_food()


create_board()
restart_game()

app.run()
