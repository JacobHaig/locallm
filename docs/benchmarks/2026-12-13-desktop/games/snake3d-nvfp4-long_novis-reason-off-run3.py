from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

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

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.rgb(50, 130, 50),
        parent=floor
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.rgb(50, 130, 50),
        parent=floor
    )

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR, shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR, shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR, shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR, shader=lit_with_shadows_shader))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
current_speed = INITIAL_SPEED
move_timer = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(wx, wy, wz),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )


def create_snake_segment(gx, gz):
    wx, wy, wz = grid_to_world(gx, gz)
    ent = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=(wx, wy, wz),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader
    )
    snake_entities.append(ent)


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, current_speed, move_timer
    global food_entity, food_pos

    for ent in snake_entities:
        destroy(ent)
    snake_entities.clear()
    snake_segments.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_timer = 0

    for i in range(3):
        seg = (start_x - i, start_z)
        snake_segments.append(seg)
        create_snake_segment(seg[0], seg[1])

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global direction, next_direction, snake_segments, score
    global game_over, current_speed, move_timer, food_pos

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[-1]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.append(new_head)
    create_snake_segment(new_head[0], new_head[1])

    if new_head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        old = snake_segments.pop(0)
        if snake_entities:
            destroy(snake_entities.pop(0))

    if food_entity:
        food_entity.y = 0.5 + abs(sin(time.real_time * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
