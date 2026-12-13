from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

Direction = Entity()
Direction.value = (1, 0)
NextDirection = Entity()
NextDirection.value = (1, 0)

snake_body = []
snake_direction = [1, 0]
next_direction = [1, 0]
food_pos = [0, 0]
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_entities = []
food_entity = None
ground = None
walls = []
score_text = None
game_over_text = None
restart_text = None
speed_text = None

floor_mat = lit_with_shadows_shader
wall_mat = lit_with_shadows_shader
snake_mat = lit_with_shadows_shader
food_mat = lit_with_shadows_shader


def create_board():
    global ground, walls
    ground = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.rgb(34, 85, 34),
        shader=floor_mat,
        receive_collider=True
    )
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if (i + j) % 2 == 0:
                Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.98, 0.02, CELL_SIZE * 0.98),
                    position=(
                        (i - GRID_SIZE // 2 + 0.5) * CELL_SIZE,
                        0.01,
                        (j - GRID_SIZE // 2 + 0.5) * CELL_SIZE
                    ),
                    color=color.rgb(40, 100, 40),
                    shader=floor_mat
                )

    wall_color = color.rgb(80, 80, 80)
    wall_h = 0.6
    half = GRID_SIZE * CELL_SIZE / 2

    wall_positions = [
        ((0, wall_h / 2, half + 0.15), (GRID_SIZE * CELL_SIZE + 0.6, wall_h, 0.3)),
        ((0, wall_h / 2, -half - 0.15), (GRID_SIZE * CELL_SIZE + 0.6, wall_h, 0.3)),
        ((half + 0.15, wall_h / 2, 0), (0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.6)),
        ((-half - 0.15, wall_h / 2, 0), (0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.6)),
    ]
    for pos, sc in wall_positions:
        w = Entity(
            model='cube',
            scale=sc,
            position=pos,
            color=wall_color,
            shader=wall_mat
        )
        walls.append(w)


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity, food_pos
    occupied = set()
    for seg in snake_body:
        occupied.add((seg[0], seg[1]))

    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_pos = random.choice(free_cells)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])

    if food_entity:
        destroy(food_entity)

    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, 0.5, wz),
        color=color.rgb(220, 40, 40),
        shader=food_mat
    )
    food_entity.y = 0.5
    food_entity.rotation_y = 45


def create_snake_segment(gx, gy, is_head=False):
    wx, wy, wz = grid_to_world(gx, gy)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=(wx, 0.45, wz),
            color=color.rgb(30, 180, 30),
            shader=snake_mat
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=(wx, 0.4, wz),
            color=color.rgb(50, 200, 50),
            shader=snake_mat
        )
    return seg


def init_game():
    global snake_body, snake_direction, next_direction
    global score, game_over, move_timer, current_speed
    global snake_entities, food_entity
    global score_text, game_over_text, restart_text, speed_text

    snake_body = []
    snake_entities = []
    snake_direction = [1, 0]
    next_direction = [1, 0]
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_body.append([start_x - i, start_y])

    for i, seg in enumerate(snake_body):
        e = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()

    if score_text:
        destroy(score_text)
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)
    if speed_text:
        destroy(speed_text)

    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white
    )
    speed_text = Text(
        text=f'Speed: 1',
        position=(-0.85, 0.38),
        scale=1.0,
        color=color.rgb(200, 200, 200)
    )


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True

    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        scale=3,
        color=color.red,
        origin=(0, 0),
        anchor_v='center'
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        scale=1.5,
        color=color.yellow,
        origin=(0, 0),
        anchor_v='center'
    )


def update_score_text():
    global score_text, speed_text
    if score_text:
        score_text.text = f'Score: {score}'
    if speed_text:
        speed_level = int((BASE_SPEED - current_speed) / SPEED_INCREMENT) + 1
        speed_text.text = f'Speed: {speed_level}'


def move_snake():
    global snake_body, snake_direction, next_direction
    global score, current_speed, food_pos

    snake_direction = list(next_direction)
    next_direction = list(snake_direction)

    head = snake_body[0]
    new_head = [head[0] + snake_direction[0], head[1] + snake_direction[1]]

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    for i in range(len(snake_body) - 1):
        if snake_body[i] == new_head:
            end_game()
            return

    snake_body.insert(0, new_head)

    ate = False
    if new_head[0] == food_pos[0] and new_head[1] == food_pos[1]:
        ate = True
        score += 10
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        update_score_text()

    if not ate:
        snake_body.pop()

    for i, seg in enumerate(snake_entities):
        wx, wy, wz = grid_to_world(snake_body[i][0], snake_body[i][1])
        if i == 0:
            seg.position = (wx, 0.45, wz)
            seg.color = color.rgb(30, 180, 30)
        else:
            seg.position = (wx, 0.4, wz)
            t = i / max(len(snake_body) - 1, 1)
            r = int(50 + t * 30)
            g = int(200 - t * 80)
            b = int(50 + t * 30)
            seg.color = color.rgb(r, g, b)

    if ate:
        new_seg = create_snake_segment(snake_body[-1][0], snake_body[-1][1])
        snake_entities.append(new_seg)
        spawn_food()


def input(key):
    global next_direction, snake_direction, game_over

    if game_over:
        if key == 'r':
            for e in snake_entities:
                destroy(e)
            if food_entity:
                destroy(food_entity)
            init_game()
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


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time() * 3))


create_board()
init_game()
app.run()
