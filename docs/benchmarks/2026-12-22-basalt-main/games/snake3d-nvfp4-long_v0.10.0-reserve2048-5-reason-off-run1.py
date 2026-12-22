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

base_speed = 0.15
speed_increase = 0.002
min_speed = 0.05

snake_positions = []
snake_cubes = []
food_cube = None
food_pos = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = base_speed
score_text = None
game_over_text = None
restart_text = None

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_parent = Entity()
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_parent,
        model='cube',
        scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=GRID_LINE_COLOR
    )
    Entity(
        parent=grid_parent,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
        position=(0, 0.01, pos),
        color=GRID_LINE_COLOR
    )

wall_thickness = 0.3
wall_height = 0.8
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


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, CELL_SIZE / 2, z)


def spawn_food():
    global food_cube, food_pos
    occupied = set(tuple(p) for p in snake_positions)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_cube:
        destroy(food_cube)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])
    food_cube = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(wx, wy, wz),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )


def add_snake_segment(gx, gz):
    wx, wy, wz = grid_to_world(gx, gz)
    cube = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=(wx, wy, wz),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader
    )
    snake_cubes.append(cube)


def init_game():
    global snake_positions, snake_cubes, direction, next_direction, score
    global game_over, move_timer, current_speed
    global score_text, game_over_text, restart_text

    for cube in snake_cubes:
        destroy(cube)
    snake_cubes.clear()
    snake_positions.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = base_speed

    for i in range(3):
        gx = start_x - i
        snake_positions.append((gx, start_z))
        add_snake_segment(gx, start_z)

    spawn_food()

    if score_text:
        destroy(score_text)
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)

    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        anchor='center',
        scale=4,
        color=color.red,
        font='VeraMono-Bold'
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        anchor='center',
        scale=2,
        color=color.white
    )


def update_score_text():
    global score_text
    if score_text:
        score_text.text = f'Score: {score}'


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global direction, next_direction, move_timer, current_speed
    global score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_positions[-1]
    new_x = head_x + int(direction.x)
    new_z = head_z + int(direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_z)
    if new_pos in snake_positions:
        end_game()
        return

    snake_positions.append(new_pos)
    add_snake_segment(new_x, new_z)

    if new_pos == food_pos:
        score += 1
        update_score_text()
        current_speed = max(min_speed, base_speed - score * speed_increase)
        spawn_food()
    else:
        old_pos = snake_positions.pop(0)
        if old_pos in snake_cubes:
            idx = snake_cubes.index(old_pos)
            destroy(snake_cubes[idx])
            snake_cubes.pop(idx)


init_game()
app.run()
