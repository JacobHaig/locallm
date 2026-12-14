from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.3))

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.color(80, 60, 0.4),
    shader=lit_with_shadows_shader,
    double_sided=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE - CELL_SIZE / 2
    h = Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, pos),
        color=color.color(0, 0, 0.7), unlit=True
    )
    v = Entity(
        model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        color=color.color(0, 0, 0.7), unlit=True
    )

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 100, 120)
offset = -CELL_SIZE / 2
far_x = GRID_SIZE * CELL_SIZE - CELL_SIZE / 2
far_z = GRID_SIZE * CELL_SIZE - CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, offset - wall_thickness / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, far_z + wall_thickness / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(offset - wall_thickness / 2, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(far_x + wall_thickness / 2, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.05), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_materials = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False

head_material = StandardShader(ambient=color.rgb(30, 180, 30), diffuse=color.rgb(30, 180, 30), specular_color=color.white)
body_material = StandardShader(ambient=color.rgb(20, 140, 20), diffuse=color.rgb(20, 140, 20), specular_color=color.white)
food_material = StandardShader(ambient=color.rgb(220, 40, 40), diffuse=color.rgb(220, 40, 40), specular_color=color.white)


def grid_to_world(gx, gz):
    return (gx * CELL_SIZE, 0.5, gz * CELL_SIZE)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.8, 0.8, 0.8),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def create_snake():
    global snake_segments, snake_body, snake_materials
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
    snake_segments = []
    snake_materials = []
    for i, (gx, gz) in enumerate(snake_body):
        if i == 0:
            seg = Entity(
                model='cube', scale=(0.9, 0.9, 0.9),
                position=grid_to_world(gx, gz),
                color=color.rgb(30, 180, 30),
                shader=lit_with_shadows_shader
            )
        else:
            shade = max(0.3, 1.0 - i * 0.03)
            seg = Entity(
                model='cube', scale=(0.85, 0.85, 0.85),
                position=grid_to_world(gx, gz),
                color=color.rgb(int(20 * shade + 10), int(140 * shade + 10), int(20 * shade + 10)),
                shader=lit_with_shadows_shader
            )
        snake_segments.append(seg)


def add_segment():
    gx, gz = snake_body[-1]
    shade = max(0.3, 1.0 - len(snake_body) * 0.03)
    seg = Entity(
        model='cube', scale=(0.85, 0.85, 0.85),
        position=grid_to_world(gx, gz),
        color=color.rgb(int(20 * shade + 10), int(140 * shade + 10), int(20 * shade + 10)),
        shader=lit_with_shadows_shader
    )
    snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity, snake_segments

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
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
    global direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity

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
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        ate = True
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    if not ate:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        if i < len(snake_body):
            target = grid_to_world(snake_body[i][0], snake_body[i][1])
            seg.position = Vec3(target)

    if ate:
        add_segment()

    if food_entity:
        food_entity.y = 0.5 + abs(sin(time.time * 3)) * 0.2
        food_entity.rotation_y += time.dt * 90


create_snake()
spawn_food()

app.run()
