from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
EditorCamera()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(offset, 0, 0), color=color.from_hex('#3a7a33'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, offset), color=color.from_hex('#3a7a33'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='VeraMono.ttf')
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.orange, origin=(0, 0), enabled=False, font='VeraMono.ttf')

snake_body_entities = []
food_entity = None
snake = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
move_delay = MOVE_DELAY_START
move_timer = 0.0
game_over = False
food = None


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food, food_entity
    occupied = set(snake)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    food = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(*food)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, wy, wz),
                         color=color.red, shader=lit_with_shadows_shader)


def create_snake_segment(gx, gy, is_head=False):
    wx, wy, wz = grid_to_world(gx, gy)
    if is_head:
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(wx, wy, wz),
                   color=color.from_hex('#00cc44'), shader=lit_with_shadows_shader)
    else:
        e = Entity(model='cube', scale=(0.75, 0.75, 0.75), position=(wx, wy, wz),
                   color=color.from_hex('#009933'), shader=lit_with_shadows_shader)
    snake_body_entities.append(e)
    return e


def init_game():
    global snake, direction, next_direction, score, move_delay, move_timer
    global game_over, food, food_entity, snake_body_entities

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake = [(10, 10), (10, 9), (10, 8)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    move_delay = MOVE_DELAY_START
    move_timer = 0.0
    game_over = False

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    for i, (gx, gy) in enumerate(snake):
        create_snake_segment(gx, gy, is_head=(i == 0))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def step():
    global snake, direction, next_direction, score, move_delay, food

    direction = next_direction
    head_x, head_y = snake[0]
    dx, dy = direction
    new_head = (head_x + dx, head_y + dy)

    nx, ny = new_head
    if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
        end_game()
        return
    if new_head in snake:
        end_game()
        return

    snake.insert(0, new_head)
    create_snake_segment(*new_head, is_head=True)

    if new_head == food:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - score * SPEED_INCREMENT)
        spawn_food()
    else:
        old = snake.pop()
        if snake_body_entities:
            destroy(snake_body_entities[-1])

    for i, e in enumerate(snake_body_entities):
        gx, gy = snake[i]
        wx, wy, wz = grid_to_world(gx, gy)
        e.position = (wx, wy, wz)
        if i == 0:
            e.color = color.from_hex('#00ff55')
            e.scale = (0.85, 0.85, 0.85)
        else:
            t = i / max(len(snake), 1)
            g = int(180 - 80 * t)
            e.color = color.rgb(0, g, int(60 - 30 * t))
            e.scale = (0.75 - 0.15 * t, 0.75 - 0.15 * t, 0.75 - 0.15 * t)


def food_pulse():
    if food_entity and not game_over:
        s = 0.7 + 0.1 * sin(time.real_time * 4)
        food_entity.scale = (s, s, s)
        food_entity.rotation_y += time.dt * 90


def input(key):
    global direction, next_direction, game_over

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

    food_pulse()

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_delay:
        move_timer -= move_delay
        step()


init_game()
app.run()
