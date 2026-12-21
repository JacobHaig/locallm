from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray(0.3)
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

Direction = Entity(enabled=False)
Snake = []
food = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
direction = (0, 1)
next_direction = (0, 1)
score_text = None
game_over_text = None
restart_text = None
wall_entities = []
snake_entities = []
food_entity = None


def grid_to_world(x, y):
    wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_board():
    floor = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.gray(0.15),
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE)
    )
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='cube', scale=(0.05, 0.1, GRID_SIZE * CELL_SIZE),
               position=(pos, 0.01, 0), color=color.gray(0.25))
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, 0.05),
               position=(0, 0.01, pos), color=color.gray(0.25))

    wall_thickness = 0.3
    wall_height = 1.0
    half = GRID_SIZE * CELL_SIZE / 2

    walls = [
        ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, scale in walls:
        w = Entity(model='cube', position=pos, scale=scale, color=WALL_COLOR)
        wall_entities.append(w)


def spawn_food():
    global food, food_entity
    occupied = set((s[0], s[1]) for s in Snake)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    food = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    pos = grid_to_world(food[0], food[1])
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=pos, color=FOOD_COLOR)


def init_snake():
    global Snake, direction, next_direction
    Snake = [(10, 10), (10, 9), (10, 8)]
    direction = (0, 1)
    next_direction = (0, 1)


def update_snake_visuals():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, (x, y) in enumerate(Snake):
        pos = grid_to_world(x, y)
        if i == 0:
            c = color.green
            s = 0.9
        else:
            c = SNAKE_COLOR
            s = 0.85
        e = Entity(model='cube', scale=(s, s, s), position=pos, color=c)
        snake_entities.append(e)


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(text='GAME OVER', position=(0, 0.3, 0),
                          scale=5, origin=(0, 0), color=color.red, font='Consolas')
    restart_text = Text(text='Press R to restart', position=(0, 0.15, 0),
                        scale=2, origin=(0, 0), color=color.white, font='Consolas')


def restart_game():
    global game_over, score, current_speed, move_timer, game_over_text, restart_text, score_text
    game_over = False
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None
    if score_text:
        destroy(score_text)
    init_snake()
    update_snake_visuals()
    spawn_food()
    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45),
                      scale=2, color=color.white, font='Consolas')


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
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


def update(input_dt):
    global move_timer, direction, next_direction, score, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_y = Snake[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if (new_x, new_y) in Snake:
        end_game()
        return

    Snake.insert(0, (new_x, new_y))

    # Check food
    if (new_x, new_y) == food:
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        if score_text:
            score_text.text = f'Score: {score}'
        spawn_food()
    else:
        Snake.pop()

    update_snake_visuals()


create_board()
init_snake()
update_snake_visuals()
spawn_food()
score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45),
                  scale=2, color=color.white, font='Consolas')

app.run()
