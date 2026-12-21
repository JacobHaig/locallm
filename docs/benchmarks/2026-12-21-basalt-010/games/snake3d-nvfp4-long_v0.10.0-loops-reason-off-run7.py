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
GRID_LINE_COLOR = color.gray(0.3)

base_speed = 0.18
speed_increment = 0.002
min_speed = 0.06

game_over = False
score = 0
move_timer = 0.0
current_speed = base_speed

snake_body = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = None

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=GRID_LINE_COLOR
    )
    v_line = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=GRID_LINE_COLOR
    )

wall_thickness = 0.3
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center',
                      origin=(0, 0))

snake_entities = []
food_entity = None


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, CELL_SIZE / 2, z)


def create_snake_segment(gx, gz, is_head=False):
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=color.white if is_head else SNAKE_COLOR,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    snake_entities.append(e)
    return e


def spawn_food():
    global food_position, food_entity
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(food_position[0], food_position[1]),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_body, snake_direction, next_direction, game_over, score
    global current_speed, food_position, food_entity, game_over_text

    game_over = False
    score = 0
    current_speed = base_speed
    score_text.text = 'Score: 0'
    game_over_text.text = ''

    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    for i, (gx, gz) in enumerate(snake_body):
        create_snake_segment(gx, gz, is_head=(i == 0))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


def update(input):
    global move_timer, snake_body, snake_direction, next_direction
    global score, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0.0

    snake_direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail since it moves away, unless growing)
    check_body = snake_body[:-1] if new_head != food_position else snake_body
    if new_head in check_body:
        end_game()
        return

    # Move snake
    snake_body.insert(0, new_head)

    # Check food
    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(min_speed, base_speed - score * speed_increment)
        spawn_food()
    else:
        snake_body.pop()

    # Update visuals
    for i, e in enumerate(snake_entities):
        if i < len(snake_body):
            e.position = grid_to_world(snake_body[i][0], snake_body[i][1])
            e.color = color.white if i == 0 else SNAKE_COLOR

    # Add new entity if snake grew
    while len(snake_entities) < len(snake_body):
        idx = len(snake_entities)
        create_snake_segment(snake_body[idx][0], snake_body[idx][1], is_head=(idx == 0))

    # Update head color (previous head becomes body)
    if len(snake_entities) > 1:
        snake_entities[1].color = SNAKE_COLOR
    if len(snake_entities) > 0:
        snake_entities[0].color = color.white

    # Animate food
    if food_entity:
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
