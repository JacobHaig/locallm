from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

wall_thickness = 0.3
wall_height = 0.8
wall_color = color.from_hex('#8B4513')

wall_north = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(0, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2),
    color=wall_color,
    shader=lit_with_shadows_shader,
    collider='box'
)
wall_south = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(0, wall_height / 2, -GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2),
    color=wall_color,
    shader=lit_with_shadows_shader,
    collider='box'
)
wall_east = Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2, 0),
    color=wall_color,
    shader=lit_with_shadows_shader,
    collider='box'
)
wall_west = Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2, 0),
    color=wall_color,
    shader=lit_with_shadows_shader,
    collider='box'
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=grid_line_color
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos),
        color=grid_line_color
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.gray
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    origin=(0, 0),
    scale=3,
    color=color.red
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    origin=(0, 0),
    scale=2,
    color=color.yellow
)

title_text = Text(
    text='3D SNAKE',
    position=(0, 0.45),
    origin=(0, 0),
    scale=2.5,
    color=color.gold
)

snake_body = []
snake_direction = Direction(1, 0, 0)
next_direction = Direction(1, 0, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_meshes = []


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def create_snake_segment(gx, gz, is_head=False):
    world_pos = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=world_pos,
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader,
            collider='box'
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=world_pos,
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader,
            collider='box'
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    world_pos = grid_to_world(food_position[0], food_position[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(world_pos.x, 0.5, world_pos.z),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_body, snake_direction, next_direction, score
    global game_over, move_timer, current_speed
    global food_entity, food_position

    for seg in snake_meshes:
        destroy(seg)
    snake_meshes.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    snake_direction = Direction(1, 0, 0)
    next_direction = Direction(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    for i, (gx, gz) in enumerate(snake_body):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_meshes.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_meshes:
        seg.color = color.from_hex('#660000')
    if food_entity:
        food_entity.color = color.from_hex('#660000')


def update_food_animation():
    global food_entity
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time * 3))


def input(key):
    global next_direction, snake_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction(0, 0, -1):
            next_direction = Direction(0, 0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != Direction(0, 0, 1):
            next_direction = Direction(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction(1, 0, 0):
            next_direction = Direction(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction(-1, 0, 0):
            next_direction = Direction(1, 0, 0)


def update(input):
    global snake_body, snake_direction, next_direction
    global score, move_timer, current_speed, game_over

    update_food_animation()

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head_gx, head_gz = snake_body[0]
    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    # Check wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail since it will move)
    new_pos = (new_gx, new_gz)
    if new_pos in snake_body[:-1]:
        end_game()
        return

    # Move snake
    snake_body.insert(0, new_pos)

    # Check food
    ate = False
    if new_pos == food_position:
        score += 1
        ate = True
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()

    if not ate:
        snake_body.pop()

    # Update meshes
    for i, seg in enumerate(snake_meshes):
        destroy(seg)
    snake_meshes.clear()

    for i, (gx, gz) in enumerate(snake_body):
        if i == 0:
            seg = create_snake_segment(gx, gz, is_head=True)
        else:
            # Gradient color for body
            ratio = i / max(len(snake_body) - 1, 1)
            r = int(0 * (1 - ratio) + 0 * ratio)
            g = int(180 * (1 - ratio) + 80 * ratio)
            b = int(60 * (1 - ratio) + 30 * ratio)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * (0.85 - 0.2 * ratio), CELL_SIZE * 0.85, CELL_SIZE * (0.85 - 0.2 * ratio)),
                position=grid_to_world(gx, gz),
                color=color.rgb(r, g, b),
                shader=lit_with_shadows_shader
            )
        snake_meshes.append(seg)


init_game()
app.run()
