from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_INTERVAL_START = 0.22
MOVE_INTERVAL_MIN = 0.07
SPEED_INCREMENT = 0.004

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

wall_thickness = 0.3
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

for pos, scale in [
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]:
    Entity(
        model='cube',
        position=pos,
        scale=scale,
        color=color.rgb(80, 80, 80),
        shader=lit_with_shadows_shader,
        collider='box'
    )

for i in range(GRID_SIZE + 1):
    offset = -half + i * CELL_SIZE
    Entity(
        model='cube',
        position=(offset, 0.01, 0),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 160, 50),
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        position=(0, 0.01, offset),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        color=color.rgb(50, 160, 50),
        shader=lit_with_shadows_shader
    )

camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))
camera.rotation = (50, 0, 0)

DirectionalLight(position=(5, 15, -5), shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

DirectionalLight(position=(-5, 10, 5), rotation=(-40, 150, 0), color=color.rgb(40, 40, 60))

score_text = Text(
    text='Score: 0',
    position=(0, 0.45, 0),
    scale=1.2,
    origin=(0, 0),
    color=color.white,
    font='Consolas',
    look_at=Vec3(0, 22, -18)
)

game_over_text = Text(
    text='',
    position=(0, 0, 0),
    scale=2,
    origin=(0, 0),
    color=color.red,
    font='Consolas',
    enabled=False
)

restart_text = Text(
    text='',
    position=(0, -0.1, 0),
    scale=1.2,
    origin=(0, 0),
    color=color.yellow,
    font='Consolas',
    enabled=False
)

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
move_interval = MOVE_INTERVAL_START
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    col = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
    e = Entity(
        model='cube',
        position=grid_to_world(gx, gz),
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        color=col,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(fx, fz),
        position_y=0.5,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fz)


def init_game():
    global snake_segments, snake_entities, direction, pending_direction
    global score, game_over, move_timer, move_interval, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    occupied = set()
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    move_interval = MOVE_INTERVAL_START

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))

    for i, seg in enumerate(snake_segments):
        e = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def update():
    global direction, pending_direction, score, game_over
    global move_timer, move_interval

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, 1):
            pending_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, -1):
            pending_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            pending_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            pending_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        direction = pending_direction

        head_x, head_z = snake_segments[0]
        new_x = head_x + direction[0]
        new_z = head_z + direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            end_game()
            return

        if (new_x, new_z) in occupied:
            end_game()
            return

        snake_segments.insert(0, (new_x, new_z))
        occupied.add((new_x, new_z))

        ate = False
        if food_entity and (new_x, new_z) == food_entity.food_pos:
            score += 1
            ate = True
            score_text.text = f'Score: {score}'
            move_interval = max(MOVE_INTERVAL_MIN, move_interval - SPEED_INCREMENT)

        if not ate:
            old_seg = snake_segments.pop()
            occupied.discard(old_seg)

        for i, e in enumerate(snake_entities):
            e.position = grid_to_world(snake_segments[i][0], snake_segments[i][1])
            if i == 0:
                e.color = color.rgb(0, 220, 0)
            else:
                e.color = color.rgb(0, 140 + (i * 3) % 60, 0)

        if ate:
            new_e = create_snake_segment(snake_segments[-1][0], snake_segments[-1][1])
            snake_entities.append(new_e)
            spawn_food()

    if food_entity:
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
