from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h = Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos), color=color.from_hex('#3a7a33')
    )
    v = Entity(
        model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.from_hex('#3a7a33')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=1.8,
                    color=color.orange, origin=(0.5, 0.5), enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
current_speed = SPEED_START
move_timer = 0.0
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        seg = Entity(
            model='cube', scale=(0.85, 0.7, 0.85),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#00cc44'),
            texture='white_cube',
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(model='sphere', scale=0.15, color=color.black, parent=seg,
                       position=(-0.2, 0.2, 0.35))
        eye_r = Entity(model='sphere', scale=0.15, color=color.black, parent=seg,
                       position=(0.2, 0.2, 0.35))
    else:
        seg = Entity(
            model='cube', scale=(0.75, 0.6, 0.75),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#009933'),
            texture='white_cube',
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_positions)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.6, 0.6, 0.6),
        position=grid_to_world(food_pos[0], food_pos[1]),
        color=color.red,
        texture='white_cube',
        shader=lit_with_shadows_shader
    )


snake_positions = []


def init_game():
    global snake_segments, snake_positions, direction, next_direction
    global score, game_over, current_speed, move_timer
    global food_entity, food_pos, game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_positions = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_positions.append((gx, start_z))
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_segments.append(seg)

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#666666')
    if food_entity:
        food_entity.color = color.gray


def update():
    global direction, next_direction, score, game_over, current_speed
    global move_timer, food_pos

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0.0

    direction = next_direction

    head_x, head_z = snake_positions[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_positions[1:]:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    snake_positions.insert(0, (new_x, new_z))

    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    if len(snake_segments) > 0:
        old_head = snake_segments[0]
        old_head.parent = None
        old_head.color = color.from_hex('#009933')
        old_head.scale = (0.75, 0.6, 0.75)
        for child in old_head.children:
            destroy(child)

    snake_segments.insert(0, new_seg)

    if not ate:
        snake_positions.pop()
        old_tail = snake_segments.pop()
        destroy(old_tail)
    else:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(speed_text.text) and ""}{int((SPEED_START - current_speed) / SPEED_START * 100)}% faster'
        spawn_food()

    for i, seg in enumerate(snake_segments):
        gx, gz = snake_positions[i]
        seg.animate_position(grid_to_world(gx, gz), duration=current_speed * 0.8)

    if food_entity:
        food_entity.y = 0.35 + abs(sin(time.time * 3)) * 0.2
        food_entity.rotation_y += time.dt * 90


def sin(x):
    import math
    return math.sin(x)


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


init_game()
app.run()
