from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray(0.3)
FLOOR_COLOR = color.gray(0.15)
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MAX_SPEED = 0.06

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02), y=0.01, z=pos, color=color.gray(0.3))
    v = Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE), y=0.01, x=pos, color=color.gray(0.3))
    grid_lines.extend([h, v])

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=WALL_COLOR, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gy):
    return Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader
    )


def create_head(gx, gy):
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.95, CELL_SIZE * 0.85, CELL_SIZE * 0.95),
        position=grid_to_world(gx, gy),
        color=color.green,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_y) for s in snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fy),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )
    food_entity.grid_x = fx
    food_entity.grid_y = fy


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global current_speed, move_timer, food_entity

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    head = create_head(start_x, start_y)
    head.grid_x = start_x
    head.grid_y = start_y
    snake_segments.append(head)

    for i in range(1, 3):
        seg = create_snake_segment(start_x - i, start_y)
        seg.grid_x = start_x - i
        seg.grid_y = start_y
        snake_segments.append(seg)

    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)


def update(input):
    global snake_direction, next_direction, score, game_over
    global current_speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_segments[0]
    dx, dy = snake_direction
    new_x = head.grid_x + dx
    new_y = head.grid_y + dy

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        trigger_game_over()
        return

    # Check self collision
    for seg in snake_segments:
        if seg.grid_x == new_x and seg.grid_y == new_y:
            trigger_game_over()
            return

    # Move snake: shift positions
    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].grid_x = snake_segments[i - 1].grid_x
        snake_segments[i].grid_y = snake_segments[i - 1].grid_y
        snake_segments[i].position = grid_to_world(snake_segments[i].grid_x, snake_segments[i].grid_y)

    head.grid_x = new_x
    head.grid_y = new_y
    head.position = grid_to_world(new_x, new_y)

    # Check food
    if food_entity and head.grid_x == food_entity.grid_x and head.grid_y == food_entity.grid_y:
        score += 1
        score_text.text = f'Score: {score}'

        # Add new segment at tail position
        tail = snake_segments[-1]
        new_seg = create_snake_segment(tail.grid_x, tail.grid_y)
        new_seg.grid_x = tail.grid_x
        new_seg.grid_y = tail.grid_y
        snake_segments.append(new_seg)

        # Increase speed
        current_speed = max(MAX_SPEED, BASE_SPEED - score * SPEED_INCREMENT)

        spawn_food()


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


init_game()
app.run()
