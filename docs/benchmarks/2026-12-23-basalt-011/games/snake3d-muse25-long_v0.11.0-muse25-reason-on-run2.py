import random
from ursina import *

BOARD_SIZE = 20
CELL_SIZE = 1.0

app = Ursina()

camera.position = (0, 24, -17)
camera.rotation_x = 55
camera.fov = 55

# Board tiles (checkerboard)
for x in range(BOARD_SIZE):
    for y in range(BOARD_SIZE):
        tile_color = color.rgb(60, 70, 60) if (x + y) % 2 == 0 else color.rgb(45, 55, 45)
        Entity(
            model='cube',
            position=(x - 9.5, -0.1, y - 9.5),
            scale=(1, 0.2, 1),
            color=tile_color,
        )

# Walls
wall_color = color.rgb(70, 80, 110)
Entity(model='cube', position=(0, 0.5, -10.5), scale=(22, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, 10.5), scale=(22, 1, 1), color=wall_color)
Entity(model='cube', position=(-10.5, 0.5, 0), scale=(1, 1, 22), color=wall_color)
Entity(model='cube', position=(10.5, 0.5, 0), scale=(1, 1, 22), color=wall_color)

# Food
food = Entity(model='cube', scale=0.7, color=color.rgb(255, 60, 60), position=(0, 0.35, 0))

# UI
score_text = Text(text='Score: 0', x=-0.9, y=0.9, scale=2, alignment='left', color=color.white)
game_over_text = Text(
    text='GAME OVER!\nPress R to Restart',
    x=0, y=0, scale=3.5, alignment='center',
    color=color.red, visible=False,
)
Text(
    text='Arrow Keys / WASD to steer',
    x=0, y=-0.92, scale=1.5, alignment='center', color=color.white,
)

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = None
food_pos = (0, 0)
score = 0
move_interval = 0.18
move_timer = 0.0
playing = True


def grid_to_world(pos, y=0.45):
    return (pos[0] - 9.5, y, pos[1] - 9.5)


def spawn_food():
    global food_pos
    free_cells = [
        (x, y)
        for x in range(BOARD_SIZE)
        for y in range(BOARD_SIZE)
        if (x, y) not in snake
    ]
    food_pos = random.choice(free_cells)
    food.position = grid_to_world(food_pos, 0.35)
    food.scale = 0.7


def refresh_snake():
    while len(snake_entities) < len(snake):
        seg = Entity(model='cube', scale=0.9, color=color.rgb(80, 220, 80))
        snake_entities.append(seg)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = color.rgb(40, 200, 40) if i == 0 else color.rgb(80, 220, 80)


def game_over():
    global playing
    playing = False
    game_over_text.visible = True
    if snake_entities:
        snake_entities[0].color = color.red


def reset_game():
    global snake, direction, pending_direction, score, move_interval, move_timer, playing
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = None
    score = 0
    move_interval = 0.18
    move_timer = 0.0
    playing = True
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()
    refresh_snake()


def move_snake():
    global direction, pending_direction, score, move_interval
    if pending_direction is not None:
        direction = pending_direction
        pending_direction = None

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new_head[0] < BOARD_SIZE and 0 <= new_head[1] < BOARD_SIZE):
        game_over()
        return

    eating = new_head == food_pos
    if new_head in (snake if eating else snake[:-1]):
        game_over()
        return

    snake.insert(0, new_head)
    if eating:
        score += 1
        move_interval = max(0.07, move_interval - 0.007)
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
    refresh_snake()


def input(key):
    global pending_direction
    if key == 'r':
        reset_game()
        return
    if not playing:
        return

    new_dir = None
    if key == 'up' or key == 'w':
        new_dir = (0, -1)
    elif key == 'down' or key == 's':
        new_dir = (0, 1)
    elif key == 'left' or key == 'a':
        new_dir = (-1, 0)
    elif key == 'right' or key == 'd':
        new_dir = (1, 0)

    if new_dir is None:
        return
    if pending_direction is not None:
        return
    if new_dir == direction or new_dir == (-direction[0], -direction[1]):
        return
    pending_direction = new_dir


def update():
    global move_timer
    if not playing:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        move_snake()


reset_game()
app.run()
