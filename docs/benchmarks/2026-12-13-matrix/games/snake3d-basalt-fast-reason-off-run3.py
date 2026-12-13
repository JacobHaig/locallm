from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BODY_COLOR = color.green
HEAD_COLOR = color.yellow

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

wall_objects = []
snake_objects = []
food_object = None
score_text = None
game_over_text = None

snake = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.2
speed = base_speed


def grid_to_world(x, y):
    wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_board():
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            pos = grid_to_world(x, y)
            Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.95, 0.1, CELL_SIZE * 0.95),
                color=color.dark_gray if (x + y) % 2 == 0 else color.gray,
                collider=None
            )


def create_walls():
    for x in range(GRID_SIZE):
        pos = grid_to_world(x, -1)
        w = Entity(model='cube', position=(pos[0], 0.5, pos[2]),
                   scale=(CELL_SIZE, 1.0, CELL_SIZE), color=WALL_COLOR, collider=None)
        wall_objects.append(w)
        pos = grid_to_world(x, GRID_SIZE)
        w = Entity(model='cube', position=(pos[0], 0.5, pos[2]),
                   scale=(CELL_SIZE, 1.0, CELL_SIZE), color=WALL_COLOR, collider=None)
        wall_objects.append(w)
    for y in range(GRID_SIZE):
        pos = grid_to_world(-1, y)
        w = Entity(model='cube', position=(pos[0], 0.5, pos[2]),
                   scale=(CELL_SIZE, 1.0, CELL_SIZE), color=WALL_COLOR, collider=None)
        wall_objects.append(w)
        pos = grid_to_world(GRID_SIZE, y)
        w = Entity(model='cube', position=(pos[0], 0.5, pos[2]),
                   scale=(CELL_SIZE, 1.0, CELL_SIZE), color=WALL_COLOR, collider=None)
        wall_objects.append(w)


def spawn_food():
    global food_object
    if food_object:
        destroy(food_object)
    free_cells = []
    snake_set = set(snake)
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in snake_set:
                free_cells.append((x, y))
    if free_cells:
        pos = random.choice(free_cells)
        world_pos = grid_to_world(pos[0], pos[1])
        food_object = Entity(
            model='cube',
            position=(world_pos[0], 0.7, world_pos[2]),
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            color=FOOD_COLOR,
            collider=None
        )
        food_cell = pos


def add_snake_segment(cell, is_head=False):
    world_pos = grid_to_world(cell[0], cell[1])
    c = HEAD_COLOR if is_head else BODY_COLOR
    obj = Entity(
        model='cube',
        position=(world_pos[0], 0.6, world_pos[2]),
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        color=c,
        collider=None
    )
    snake_objects.append(obj)
    return obj


def init_game():
    global snake, direction, next_direction, score, game_over, speed, move_timer
    global food_object, score_text, game_over_text

    snake = [(GRID_SIZE // 2, GRID_SIZE // 2),
             (GRID_SIZE // 2, GRID_SIZE // 2 - 1),
             (GRID_SIZE // 2, GRID_SIZE // 2 - 2)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    speed = base_speed
    move_timer = 0.0

    for obj in snake_objects:
        destroy(obj)
    snake_objects.clear()
    if food_object:
        destroy(food_object)
        food_object = None
    if score_text:
        destroy(score_text)
    if game_over_text:
        destroy(game_over_text)

    for i, cell in enumerate(snake):
        add_snake_segment(cell, is_head=(i == 0))

    spawn_food()
    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45),
                      scale=2, color=color.white)
    game_over_text = Text(text='', position=(0, 0), scale=3,
                          color=color.red, anchor='center')


def update_score_text():
    global score_text
    if score_text:
        score_text.text = f'Score: {score}'


def game_step():
    global snake, direction, next_direction, score, game_over, speed, food_object, game_over_text

    direction = next_direction

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    # Check self collision
    if new_head in snake:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    snake.insert(0, new_head)

    # Check food
    ate = False
    if food_object and new_head == food_cell:
        score += 1
        ate = True
        update_score_text()
        speed = max(0.05, base_speed - score * 0.008)

    if not ate:
        snake.pop()

    # Update visuals
    for i, obj in enumerate(snake_objects):
        world_pos = grid_to_world(snake[i][0], snake[i][1])
        obj.position = (world_pos[0], 0.6, world_pos[2])
        if i == 0:
            obj.color = HEAD_COLOR
        else:
            obj.color = BODY_COLOR

    # Add new segment if ate
    if ate:
        add_snake_segment(snake[-1], is_head=False)
        spawn_food()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0.0
        game_step()


create_board()
create_walls()
init_game()

app.run()
