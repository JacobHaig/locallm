from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scl in wall_positions:
    Entity(model='cube', position=pos, scale=scl, color=color.rgb(100, 70, 40), shader=lit_with_shadows_shader)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    offset = -half + i * CELL_SIZE
    Entity(model='cube', position=(offset, 0.01, 0), scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE), color=grid_line_color)
    Entity(model='cube', position=(0, 0.01, offset), scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02), color=grid_line_color)

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
score_text = None
game_over_text = None
restart_text = None


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def world_to_grid(pos):
    gx = int((pos[0] + half) / CELL_SIZE)
    gz = int((pos[2] + half) / CELL_SIZE)
    return (gx, gz)


def is_valid(gx, gz):
    return 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE


def spawn_food():
    global food_entity, food_position
    occupied = set()
    for seg in snake_segments:
        occupied.add((seg.grid_x, seg.grid_z))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(food_position[0], food_position[1]),
        scale=(0.8, 0.8, 0.8),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            position=grid_to_world(gx, start_z),
            scale=(0.9, 0.9, 0.9),
            color=color.lime if i == 0 else color.green,
            shader=lit_with_shadows_shader
        )
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)


def add_segment():
    last = snake_segments[-1]
    new_seg = Entity(
        model='cube',
        position=(last.x, 0.5, last.z),
        scale=(0.9, 0.9, 0.9),
        color=color.green,
        shader=lit_with_shadows_shader
    )
    new_seg.grid_x = last.grid_x
    new_seg.grid_z = last.grid_z
    snake_segments.append(new_seg)


def move_snake():
    global snake_direction, next_direction, score, game_over, current_speed

    snake_direction = next_direction

    head = snake_segments[0]
    new_gx = head.grid_x + int(snake_direction.x)
    new_gz = head.grid_z + int(snake_direction.z)

    if not is_valid(new_gx, new_gz):
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_gx and seg.grid_z == new_gz:
            end_game()
            return

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].grid_x = snake_segments[i - 1].grid_x
        snake_segments[i].grid_z = snake_segments[i - 1].grid_z
        snake_segments[i].position = grid_to_world(snake_segments[i].grid_x, snake_segments[i].grid_z)

    head.grid_x = new_gx
    head.grid_z = new_gz
    head.position = grid_to_world(new_gx, new_gz)

    if food_position and (new_gx == food_position[0] and new_gz == food_position[1]):
        score += 1
        add_segment()
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        spawn_food()

    update_score_text()


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.1, 0),
        scale=2,
        color=color.red,
        origin=(0, 0),
        lookAt=camera,
        billboard=True
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.5, 0),
        scale=1.2,
        color=color.white,
        origin=(0, 0),
        lookAt=camera,
        billboard=True
    )


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(0, 0.3, 0),
        scale=1.5,
        color=color.white,
        origin=(0, 0),
        lookAt=camera,
        billboard=True
    )


def restart_game():
    global snake_segments, snake_direction, next_direction, score, game_over, current_speed, game_over_text, restart_text, food_entity, food_position

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None
    food_position = None

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED

    create_snake()
    spawn_food()
    update_score_text()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if snake_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if snake_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if snake_direction != LEFT:
            next_direction = RIGHT


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 3)) * 0.2


create_snake()
spawn_food()
update_score_text()

app.run()
