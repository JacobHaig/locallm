from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 100, 100)
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow, anchor='center')

snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = 0.3


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    cell = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    pos = grid_to_world(cell[0], cell[1])
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=pos,
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )


def create_snake_segment(gx, gz, is_head=False):
    pos = grid_to_world(gx, gz)
    col = color.rgb(0, 200, 0) if not is_head else color.rgb(0, 255, 80)
    ent = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=pos,
        color=col,
        shader=lit_with_shadows_shader
    )
    return ent


def init_game():
    global snake_body, snake_entities, direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity

    snake_body = []
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = 1.0 / current_speed

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        snake_entities.append(create_snake_segment(gx, start_z, is_head=(i == 0)))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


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
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


def update(input):
    global direction, next_direction, score, game_over, move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))
    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_entities.append(new_seg)

    if len(snake_entities) > 1:
        old_head = snake_entities[-2]
        old_head.color = color.rgb(0, 200, 0)
    new_seg.color = color.rgb(0, 255, 80)

    if (new_x, new_z) == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                           int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
        current_speed += SPEED_INCREMENT
        move_interval = max(MIN_SPEED, 1.0 / current_speed)
    else:
        removed = snake_body.pop(0)
        if snake_entities:
            destroy(snake_entities[0])
            snake_entities.pop(0)

    if snake_entities:
        snake_entities[-1].color = color.rgb(0, 255, 80)


init_game()
app.run()
