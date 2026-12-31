import random
from ursina import *

GRID = 20
HALF = GRID // 2

app = Ursina(title='3D Snake', borderless=False)

HEAD_COLOR = color.rgb(120, 255, 120)
BODY_COLOR = color.rgb(0, 180, 0)
BOARD_COLOR = color.rgb(40, 40, 50)
WALL_COLOR = color.rgb(90, 90, 100)

# Board and walls
board = Entity(model='cube', scale=(GRID + 0.6, 0.5, GRID + 0.6),
               position=(0, -0.25, 0), color=BOARD_COLOR)

Entity(model='cube', scale=(GRID + 2, 1.6, 1),
       position=(0, 0.5, -HALF - 0.5), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 2, 1.6, 1),
       position=(0, 0.5, HALF + 0.5), color=WALL_COLOR)
Entity(model='cube', scale=(1, 1.6, GRID + 2),
       position=(-HALF - 0.5, 0.5, 0), color=WALL_COLOR)
Entity(model='cube', scale=(1, 1.6, GRID + 2),
       position=(HALF + 0.5, 0.5, 0), color=WALL_COLOR)

food_entity = Entity(model='cube', scale=0.85, color=color.red, position=(0, 0.5, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=2.5, color=color.red)
game_over_text.visible = False
Text(text='Arrows / WASD to move  -  R to restart', position=(0, -0.46),
     scale=1.2, color=color.white)

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0.0
move_interval = 0.22


def grid_to_world(pos):
    x, y = pos
    return vec3(x - GRID // 2 + 0.5, 0.5, y - GRID // 2 + 0.5)


def spawn_food():
    global food_pos
    free_cells = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    food_entity.position = grid_to_world(food_pos)


def refresh_snake():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', scale=0.9, color=BODY_COLOR, position=(0, 0.5, 0)))
    for i, pos in enumerate(snake):
        ent = snake_entities[i]
        ent.position = grid_to_world(pos)
        ent.color = HEAD_COLOR if i == 0 else BODY_COLOR


def reset_game():
    global snake, direction, pending_direction, score, game_over, move_timer, move_interval
    snake = [(10, 10), (9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    move_interval = 0.22
    for ent in snake_entities:
        destroy(ent)
    snake_entities.clear()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    game_over_text.visible = False
    spawn_food()
    refresh_snake()


def move_snake():
    global direction, score, move_interval, game_over
    direction = pending_direction
    hx, hy = snake[0]
    new_head = (hx + direction[0], hy + direction[1])

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.visible = True
        return

    will_eat = new_head == food_pos
    if new_head in (snake if will_eat else snake[:-1]):
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.visible = True
        return

    snake.insert(0, new_head)
    if will_eat:
        score += 1
        move_interval = max(0.07, 0.22 - score * 0.008)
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
    if game_over:
        return
    if key == 'up' or key == 'w':
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key == 'down' or key == 's':
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key == 'right' or key == 'd':
        if direction != (-1, 0):
            pending_direction = (1, 0)
    elif key == 'left' or key == 'a':
        if direction != (1, 0):
            pending_direction = (-1, 0)


def update():
    global move_timer
    food_entity.rotation_y += time.dt * 90
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()


camera.position = vec3(0, 22, -16)
camera.look_at(vec3(0, 0, 0))
camera.fov = 50

reset_game()
app.run()
