import math
import random
from ursina import *

GRID_SIZE = 20

window.title = '3D Snake'

camera.position = (0, 25, -19)
camera.fov = 50
camera.look_at(Vector3(0, 0, 0))


def grid_to_world(pos):
    return Vector3(pos[0] - 9.5, 0.5, pos[1] - 9.5)


def create_board():
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            tile_color = color.rgb(190, 210, 190) if (x + z) % 2 == 0 else color.rgb(150, 180, 150)
            Entity(
                model='cube',
                color=tile_color,
                position=Vector3(x - 9.5, -0.1, z - 9.5),
                scale=Vector3(1, 0.2, 1),
            )
    Entity(model='cube', color=color.dark_gray, position=Vector3(0, 0.5, -10.5), scale=Vector3(22, 1, 1))
    Entity(model='cube', color=color.dark_gray, position=Vector3(0, 0.5, 10.5), scale=Vector3(22, 1, 1))
    Entity(model='cube', color=color.dark_gray, position=Vector3(-10.5, 0.5, 0), scale=Vector3(1, 1, 22))
    Entity(model='cube', color=color.dark_gray, position=Vector3(10.5, 0.5, 0), scale=Vector3(1, 1, 22))


create_board()

score_text = Text(
    text='Score: 0',
    parent=camera.ui,
    position=(-0.85, 0.45),
    origin_x=-1,
    origin_y=1,
    color=color.white,
)
instructions_text = Text(
    text='Arrow Keys / WASD to move - Press R to restart',
    parent=camera.ui,
    position=(0, -0.45),
    origin_x=0,
    origin_y=0,
    color=color.white,
)
game_over_text = Text(
    text='',
    parent=camera.ui,
    position=(0, 0),
    origin_x=0,
    origin_y=0,
    color=color.red,
)

snake = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food = None
score = 0
move_interval = 0.22
timer = 0.0
food_timer = 0.0
game_over = False

KEY_DIRECTIONS = {
    'up': (0, 1),
    'w': (0, 1),
    'down': (0, -1),
    's': (0, -1),
    'left': (-1, 0),
    'a': (-1, 0),
    'right': (1, 0),
    'd': (1, 0),
}


def spawn_food():
    global food_pos, food
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        set_game_over()
        return
    food_pos = random.choice(free_cells)
    if food is None:
        food = Entity(
            model='cube',
            color=color.red,
            position=grid_to_world(food_pos),
            scale=0.8,
        )
    else:
        food.position = grid_to_world(food_pos)


def set_game_over():
    global game_over
    game_over = True
    game_over_text.text = f"GAME OVER!\nScore: {score}\nPress R to restart"
    if snake_entities:
        snake_entities[0].color = color.red


def step_snake():
    global direction, score, move_interval
    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        set_game_over()
        return

    eating = new_head == food_pos
    body = snake if eating else snake[:-1]
    if new_head in body:
        set_game_over()
        return

    snake.insert(0, new_head)

    if eating:
        score += 10
        score_text.text = f"Score: {score}"
        move_interval = max(0.07, move_interval - 0.007)
        snake_entities.append(Entity(
            model='cube',
            color=color.rgb(40, 180, 40),
            position=grid_to_world(snake[-1]),
            scale=0.9,
        ))
        spawn_food()
    else:
        snake.pop()

    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)


def reset_game():
    global snake, snake_entities, direction, next_direction, score, move_interval, timer, game_over
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    snake = [(5, 10), (4, 10), (3, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_interval = 0.22
    timer = 0.0
    game_over = False
    for i, pos in enumerate(snake):
        snake_entities.append(Entity(
            model='cube',
            color=color.rgb(80, 255, 80) if i == 0 else color.rgb(40, 180, 40),
            position=grid_to_world(pos),
            scale=0.9,
        ))
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    spawn_food()


def input(key):
    global next_direction
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in KEY_DIRECTIONS:
        new_direction = KEY_DIRECTIONS[key]
        if new_direction == next_direction:
            return
        if new_direction[0] == -next_direction[0] and new_direction[1] == -next_direction[1]:
            return
        next_direction = new_direction


def update():
    global timer, food_timer
    if food is not None:
        food_timer += time.dt
        food.scale = 0.75 + math.sin(food_timer * 5) * 0.1
        food.rotation_y += time.dt * 120
    if game_over:
        return
    timer += time.dt
    if timer >= move_interval:
        timer = 0.0
        step_snake()


reset_game()
app.run()
