from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

game_over = False
score = 0
current_speed = BASE_SPEED
snake_cells = []
direction = (0, 1)
next_direction = (0, 1)
move_timer = 0.0
food_position = (0, 0)
game_started = False

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    scale_y=0.1
)

grid_lines = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 0.4, 0.3, GRID_SIZE * CELL_SIZE + 0.4),
    position=(0, -0.15, 0),
    color=color.rgb(20, 60, 20)
)

wall_entities = []
wall_thickness = 0.3
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls_data = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scl in walls_data:
    w = Entity(model='cube', position=pos, scale=scl, color=color.rgb(100, 70, 40))
    wall_entities.append(w)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(yrot=45)

snake_entities = []
head_entity = None
food_entity = None

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0), anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), anchor='center')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.orange)


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def spawn_food():
    global food_position, food_entity
    occupied = set(snake_cells)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        food_position = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=grid_to_world(*food_position),
            color=color.red,
            texture='white_cube'
        )


def create_snake_segment(gx, gz, is_head=False):
    col = color.lime if not is_head else color.rgb(0, 200, 0)
    scl = CELL_SIZE * 0.9
    e = Entity(
        model='cube',
        scale=(scl, scl, scl),
        position=grid_to_world(gx, gz),
        color=col,
        texture='white_cube'
    )
    return e


def init_game():
    global snake_cells, direction, next_direction, game_over, score
    global current_speed, move_timer, game_started, head_entity, food_entity

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_cells = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    next_direction = (0, -1)
    game_over = False
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0.0
    game_started = False

    for i, cell in enumerate(snake_cells):
        e = create_snake_segment(cell[0], cell[1], is_head=(i == 0))
        snake_entities.append(e)

    head_entity = snake_entities[0]
    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''


def game_over_func():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    score_text.text = f'Score: {score}'


def update_snake():
    global direction, next_direction, score, current_speed, move_timer

    direction = next_direction

    head = snake_cells[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over_func()
        return

    if new_head in snake_cells:
        game_over_func()
        return

    snake_cells.insert(0, new_head)

    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {current_speed:.1f}'
        spawn_food()
    else:
        snake_cells.pop()

    for i, e in enumerate(snake_entities):
        world_pos = grid_to_world(snake_cells[i][0], snake_cells[i][1])
        e.position = world_pos
        if i == 0:
            e.color = color.rgb(0, 220, 0)
        else:
            t = i / len(snake_cells)
            e.color = color.lerp(color.lime, color.rgb(0, 100, 0), t)

    while len(snake_entities) < len(snake_cells):
        idx = len(snake_entities)
        e = create_snake_segment(snake_cells[idx][0], snake_cells[idx][1])
        snake_entities.append(e)


def input(key):
    global direction, next_direction, game_started

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
            game_started = True
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
            game_started = True
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
            game_started = True
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)
            game_started = True


def update(input):
    global move_timer, current_speed

    if game_over or not game_started:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 3)) * 0.2


init_game()
app.run()
