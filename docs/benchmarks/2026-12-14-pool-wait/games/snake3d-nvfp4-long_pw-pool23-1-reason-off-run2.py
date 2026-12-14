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
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        y=0.001,
        x=pos,
        parent=grid_lines,
        color=color.rgb(50, 120, 50)
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        y=0.001,
        z=pos,
        parent=grid_lines,
        color=color.rgb(50, 120, 50)
    )

wall_thickness = 0.3
wall_height = 0.8
wall_color = color.rgb(100, 70, 40)
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_material = lit_with_shadows_shader
snake_entities = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(grid_to_world(gx, gz)[0], CELL_SIZE * 0.35, grid_to_world(gx, gz)[1]),
            color=color.rgb(0, 200, 50),
            shader=snake_material,
            cast_shadows=True
        )
    else:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=(grid_to_world(gx, gz)[0], CELL_SIZE * 0.3, grid_to_world(gx, gz)[1]),
            color=color.rgb(0, 160, 50),
            shader=snake_material,
            cast_shadows=True
        )
    return ent


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        wx, wz = grid_to_world(pos[0], pos[1])
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.rgb(220, 30, 30),
            shader=snake_material,
            cast_shadows=True
        )
        food_entity.rotation_y = 45


def init_game():
    global snake_body, snake_entities, direction, next_direction, score
    global game_over, move_timer, current_speed, occupied, food_entity

    for ent in snake_entities:
        destroy(ent)
    if food_entity:
        destroy(food_entity)

    snake_entities = []
    snake_body = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        occupied.add((gx, start_z))
        ent = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_entities.append(ent)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False


def restart():
    global game_over
    game_over = False
    init_game()


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart()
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
    global direction, next_direction, score, game_over, move_timer, current_speed, occupied

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    if (new_x, new_z) in occupied:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    wx, wz = grid_to_world(new_x, new_z)

    ate = False
    if food_entity:
        food_pos = (round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5),
                    round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        if (new_x, new_z) == food_pos:
            ate = True

    old_tail = snake_body[-1]

    snake_body.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    head_ent = create_snake_segment(new_x, new_z, is_head=True)
    snake_entities.insert(0, head_ent)

    if len(snake_entities) > 1:
        old_head = snake_entities[1]
        old_head.color = color.rgb(0, 160, 50)
        old_head.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85)
        old_head.y = CELL_SIZE * 0.3

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        removed = snake_entities.pop()
        destroy(removed)
        snake_body.pop()
        occupied.discard(old_tail)


init_game()
app.run()
