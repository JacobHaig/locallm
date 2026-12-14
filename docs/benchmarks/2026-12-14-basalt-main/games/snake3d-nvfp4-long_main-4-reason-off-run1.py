from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_position = (0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    texture_scale=(GRID_SIZE, GRID_SIZE),
    texture='white_cube'
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    h = Entity(
        model='cube',
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.49, i * CELL_SIZE - CELL_SIZE / 2),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03),
        color=color.from_hex('#3a7a33')
    )
    v = Entity(
        model='cube',
        position=(i * CELL_SIZE - CELL_SIZE / 2, -0.49, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#3a7a33')
    )

wall_thickness = 0.3
wall_height = 1.0
walls = []
wall_color = color.from_hex('#8B4513')

walls.append(Entity(
    model='cube',
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2 - 0.5, -CELL_SIZE / 2 - wall_thickness / 2),
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    color=wall_color,
    shader=lit_with_shadows_shader
))
walls.append(Entity(
    model='cube',
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2),
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    color=wall_color,
    shader=lit_with_shadows_shader
))
walls.append(Entity(
    model='cube',
    position=(-CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    color=wall_color,
    shader=lit_with_shadows_shader
))
walls.append(Entity(
    model='cube',
    position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    color=wall_color,
    shader=lit_with_shadows_shader
))

head_material = color.from_hex('#00cc44')
body_material = color.from_hex('#009933')
food_material = color.from_hex('#ff2200')

snake_head = Entity(
    model='cube',
    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
    color=head_material,
    shader=lit_with_shadows_shader
)

food_entity = Entity(
    model='cube',
    scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
    color=food_material,
    shader=lit_with_shadows_shader
)

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    anchor='center',
    scale=3,
    color=color.red
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    anchor='center',
    scale=2,
    color=color.yellow
)


def grid_to_world(gx, gz):
    return (gx * CELL_SIZE, 0, gz * CELL_SIZE)


def spawn_food():
    global food_position, food_entity
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        food_position = random.choice(free_cells)
        wx, wy, wz = grid_to_world(*food_position)
        food_entity.position = (wx, CELL_SIZE * 0.35, wz)


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed
    global game_over_text, restart_text

    for seg in snake_segments[1:]:
        destroy(seg)

    snake_segments = [(5, 10), (4, 10), (3, 10)]
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    wx, wy, wz = grid_to_world(*snake_segments[0])
    snake_head.position = (wx, CELL_SIZE * 0.45, wz)
    snake_head.color = head_material
    snake_head.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)

    for i, seg_pos in enumerate(snake_segments[1:], 1):
        sx, sy, sz = grid_to_world(*seg_pos)
        seg = Entity(
            model='cube',
            position=(sx, CELL_SIZE * 0.45, sz),
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=body_material,
            shader=lit_with_shadows_shader
        )

    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global snake_direction, next_direction, score, game_over
    global move_timer, current_speed, snake_segments

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + snake_direction[0]
    new_z = head_z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        trigger_game_over()
        return

    if (new_x, new_z) in snake_segments:
        trigger_game_over()
        return

    ate_food = (new_x == food_position[0] and new_z == food_position[1])

    snake_segments.insert(0, (new_x, new_z))

    if not ate_food:
        old_seg = snake_segments.pop()
        destroy(old_seg)
    else:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    for i, seg_pos in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(*seg_pos)
        if i == 0:
            snake_head.position = (wx, CELL_SIZE * 0.45, wz)
        else:
            if i - 1 < len(snake_segments) - 1:
                pass
            try:
                seg_entity = None
                for child in scene():
                    pass
            except:
                pass

    rebuild_snake_visuals()


def rebuild_snake_visuals():
    global snake_segments

    head_x, head_z = snake_segments[0]
    hx, hy, hz = grid_to_world(head_x, head_z)
    snake_head.position = (hx, CELL_SIZE * 0.45, hz)

    for seg in snake_segments[1:]:
        destroy(seg)
    snake_segments = snake_segments[:]

    for i in range(1, len(snake_segments)):
        sx, sy, sz = grid_to_world(*snake_segments[i])
        seg = Entity(
            model='cube',
            position=(sx, CELL_SIZE * 0.45, sz),
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=body_material,
            shader=lit_with_shadows_shader
        )
        snake_segments[i] = seg


def trigger_game_over():
    global game_over, game_over_text, restart_text
    game_over = True
    snake_head.color = color.red
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


init_game()
app.run()
