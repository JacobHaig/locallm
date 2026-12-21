from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BASE_SPEED = 0.18
MIN_SPEED = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

Direction = Entity(enabled=False)
Direction.up = Vec3(0, 0, 1)
Direction.down = Vec3(0, 0, -1)
Direction.left = Vec3(-1, 0, 0)
Direction.right = Vec3(1, 0, 0)

snake_body = []
snake_direction = Direction.up
food = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
wall_entities = []
snake_meshes = []
food_entity = None


def grid_to_world(x, y):
    wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wy = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wy


def create_board():
    floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
                    position=(0, -0.5, 0), color=color.dark_gray, texture='white_cube',
                    texture_scale=(GRID_SIZE, GRID_SIZE))
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='plane', scale=(0.02, GRID_SIZE * CELL_SIZE, 1),
               position=(pos, -0.49, 0), rotation=(90, 0, 0), color=color.white)
        Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 0.02, 1),
               position=(0, -0.49, pos), rotation=(90, 0, 90), color=color.white)

    wall_height = 0.5
    for i in range(GRID_SIZE):
        wx, wy = grid_to_world(i, 0)
        Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.1),
               position=(wx, wall_height / 2 - 0.5, wy - CELL_SIZE / 2), color=WALL_COLOR)
        Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.1),
               position=(wx, wall_height / 2 - 0.5, wy + CELL_SIZE / 2), color=WALL_COLOR)
        wx2, wy2 = grid_to_world(0, i)
        Entity(model='cube', scale=(0.1, wall_height, CELL_SIZE),
               position=(wx2 - CELL_SIZE / 2, wall_height / 2 - 0.5, wy2), color=WALL_COLOR)
        wx3, wy3 = grid_to_world(GRID_SIZE - 1, i)
        Entity(model='cube', scale=(0.1, wall_height, CELL_SIZE),
               position=(wx3 + CELL_SIZE / 2, wall_height / 2 - 0.5, wy3), color=WALL_COLOR)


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
        wx, wy = grid_to_world(food[0], food[1])
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                             position=(wx, 0, wy), color=FOOD_COLOR)


def add_snake_segment(grid_x, grid_y):
    wx, wy = grid_to_world(grid_x, grid_y)
    seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                 position=(wx, 0, wy), color=SNAKE_COLOR)
    snake_meshes.append(seg)


def init_game():
    global snake_body, snake_direction, score, game_over, move_timer, current_speed
    global score_text, game_over_text, food_entity

    for m in snake_meshes:
        destroy(m)
    if food_entity:
        destroy(food_entity)
    if score_text:
        destroy(score_text)
    if game_over_text:
        destroy(game_over_text)

    snake_body = []
    snake_meshes = []
    snake_direction = Direction.up
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_body.append((start_x, start_y - i))

    for seg in snake_body:
        add_snake_segment(seg[0], seg[1])

    spawn_food()

    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45), scale=2, color=color.white)
    game_over_text = Text(text='', position=(-0.3, 0), scale=3, color=color.red, enabled=False)


def check_collision():
    head = snake_body[0]
    if head[0] < 0 or head[0] >= GRID_SIZE or head[1] < 0 or head[1] >= GRID_SIZE:
        return True
    if head in snake_body[1:]:
        return True
    return False


def update(input_key=None):
    global snake_body, snake_direction, score, game_over, move_timer, current_speed, food

    if game_over:
        return

    if input_key:
        if input_key in ('up_arrow', 'w'):
            if snake_direction != Direction.down:
                snake_direction = Direction.up
        elif input_key in ('down_arrow', 's'):
            if snake_direction != Direction.up:
                snake_direction = Direction.down
        elif input_key in ('left_arrow', 'a'):
            if snake_direction != Direction.right:
                snake_direction = Direction.left
        elif input_key in ('right_arrow', 'd'):
            if snake_direction != Direction.left:
                snake_direction = Direction.right

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    head = snake_body[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    snake_body.insert(0, new_head)

    if new_head == food:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        add_snake_segment(new_head[0], new_head[1])
        spawn_food()
    else:
        if check_collision():
            game_over = True
            game_over_text.text = 'GAME OVER\nPress R to restart'
            game_over_text.enabled = True
            return
        old_seg = snake_body.pop()
        if snake_meshes:
            destroy(snake_meshes.pop())
        add_snake_segment(new_head[0], new_head[1])


def input(key):
    if key == 'r':
        init_game()


create_board()
init_game()

app.run()
