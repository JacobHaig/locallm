from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

walls = []
snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_entity = None
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wy = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wy)


def create_board():
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
           position=(0, 0, 0), color=color.dark_gray, texture='white_cube',
           texture_scale=(GRID_SIZE, GRID_SIZE))
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='plane', scale=(0.05, GRID_SIZE * CELL_SIZE),
               position=(pos, 0.01, 0), rotation=(90, 0, 0), color=color.color(0, 0, 0.5))
        Entity(model='plane', scale=(0.05, GRID_SIZE * CELL_SIZE),
               position=(0, 0.01, pos), rotation=(90, 0, 90), color=color.color(0, 0, 0.5))


def create_walls():
    wall_height = 1.0
    half = GRID_SIZE * CELL_SIZE / 2
    wall_thick = 0.3
    positions = [
        ((0, wall_height / 2, half + wall_thick / 2), (GRID_SIZE * CELL_SIZE + wall_thick * 2, wall_height, wall_thick)),
        ((0, wall_height / 2, -half - wall_thick / 2), (GRID_SIZE * CELL_SIZE + wall_thick * 2, wall_height, wall_thick)),
        ((half + wall_thick / 2, wall_height / 2, 0), (wall_thick, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thick / 2, wall_height / 2, 0), (wall_thick, wall_height, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, scale in positions:
        w = Entity(model='cube', position=pos, scale=scale, color=WALL_COLOR)
        walls.append(w)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    for i in range(3):
        gx = start_x - i
        gy = start_y
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=grid_to_world(gx, gy), color=SNAKE_COLOR)
        snake_segments.append(seg)


def spawn_food():
    global food_entity, food_pos
    occupied = set()
    for seg in snake_segments:
        wx, wy, wz = seg.position
        gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gy = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        occupied.add((gx, gy))

    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                         position=grid_to_world(food_pos[0], food_pos[1]), color=FOOD_COLOR)


def get_snake_grid_pos():
    head = snake_segments[0]
    wx, wy, wz = head.position
    gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    gy = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    return (gx, gy)


def check_wall_collision(gx, gy):
    return gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE


def check_self_collision(gx, gy):
    for seg in snake_segments:
        wx, wy, wz = seg.position
        sx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        sy = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        if sx == gx and sy == gy:
            return True
    return False


def grow_snake():
    tail = snake_segments[-1]
    wx, wy, wz = tail.position
    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=(wx, wy, wz), color=SNAKE_COLOR)
    snake_segments.append(new_seg)


def move_snake():
    global food_entity, food_pos, score, game_over, current_speed

    head = snake_segments[0]
    wx, wy, wz = head.position
    gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    gy = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))

    new_gx = gx + int(next_direction.x)
    new_gy = gy + int(next_direction.z)

    if check_wall_collision(new_gx, new_gy):
        end_game()
        return

    if check_self_collision(new_gx, new_gy):
        end_game()
        return

    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        snake_segments[i].position = prev.position

    head.position = grid_to_world(new_gx, new_gy)

    if (new_gx, new_gy) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        grow_snake()
        spawn_food()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global score, game_over, current_speed, food_entity
    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if next_direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if next_direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if next_direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if next_direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update():
    global move_timer, game_over
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


create_board()
create_walls()
create_snake()
spawn_food()

score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER', origin=(0, 0), position=(0, 0.1), scale=3, color=color.red)
game_over_text.enabled = False
restart_text = Text(text='Press R to restart', origin=(0, 0), position=(0, -0.1), scale=2, color=color.white)
restart_text.enabled = False

app.run()
