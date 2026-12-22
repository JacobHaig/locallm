from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
GAME_OVER_COLOR = color.rgb(20, 20, 20)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(color=color.rgb(60, 60, 60))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=floor, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(parent=floor, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR,
                    shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR,
                    shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
                    shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
                    shader=lit_with_shadows_shader))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)

game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.35), scale=2, color=color.white,
                    origin=(0, 0), enabled=False)

snake_entities = []
food_entity = None

snake = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
base_speed = 0.2
current_speed = base_speed
move_timer = 0


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    occupied = set(snake)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        return
    fx, fy = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fy)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                         position=(wx, CELL_SIZE * 0.4, wz), color=FOOD_COLOR,
                         shader=lit_with_shadows_shader)


def add_snake_segment(gx, gy):
    wx, wz = grid_to_world(gx, gy)
    e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
               position=(wx, CELL_SIZE * 0.45, wz), color=SNAKE_COLOR,
               shader=lit_with_shadows_shader)
    snake_entities.append(e)


def init_game():
    global snake, direction, next_direction, score, game_over, current_speed, move_timer
    global food_entity, snake_entities

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake = []
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake.append((start_x - i, start_y))

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = base_speed
    move_timer = 0

    for gx, gy in snake:
        add_snake_segment(gx, gy)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(dt):
    global direction, next_direction, score, game_over, current_speed, move_timer

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head_x, head_y = snake[-1]
    dx, dy = direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake:
        end_game()
        return

    snake.append((new_x, new_y))
    add_snake_segment(new_x, new_y)

    if food_entity:
        fx, fy = grid_to_world(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5,
                                food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5)
        food_gx = round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5)
        food_gy = round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5)
        if (new_x, new_y) == (food_gx, food_gy):
            score += 1
            score_text.text = f'Score: {score}'
            current_speed = max(0.05, base_speed - score * 0.008)
            speed_text.text = f'Speed: {1 + score // 3}'
            spawn_food()
        else:
            old_x, old_y = snake.pop(0)
            if snake_entities:
                destroy(snake_entities.pop(0))

    if food_entity:
        food_entity.y = CELL_SIZE * 0.4 + abs(sin(time.real_time * 3)) * 0.2


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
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


init_game()
app.run()
