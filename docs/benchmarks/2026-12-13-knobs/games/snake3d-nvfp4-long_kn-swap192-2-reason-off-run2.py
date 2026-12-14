from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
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

for pos, scale in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=scale,
        color=color.rgb(100, 60, 30),
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    scale=2,
    color=color.red,
    origin=(0, 0),
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    scale=1.5,
    color=color.yellow,
    origin=(0, 0),
    background=True
)

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def is_valid(gx, gz):
    return 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=grid_to_world(pos[0], pos[1]),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        food_entity.y = 0.5
        return pos
    return None


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, speed, move_timer, occupied, food_entity

    snake_segments = []
    snake_entities = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_z),
            color=color.rgb(0, 180, 0) if i == 0 else color.rgb(0, 140, 0),
            shader=lit_with_shadows_shader
        )
        seg.y = 0.5
        snake_entities.append(seg)

    if food_entity:
        destroy(food_entity)
        food_entity = None

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''


def update_snake_visuals():
    for i, seg in enumerate(snake_entities):
        gx, gz = snake_segments[i]
        seg.position = grid_to_world(gx, gz)
        if i == 0:
            seg.color = color.rgb(0, 220, 0)
        else:
            shade = max(80, 180 - i * 5)
            seg.color = color.rgb(0, shade, 0)


def game_update():
    global direction, next_direction, score, game_over, speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if not is_valid(new_x, new_z):
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    food_pos = None
    if food_entity:
        fx, fy, fz = food_entity.position
        for gx in range(GRID_SIZE):
            for gz in range(GRID_SIZE):
                wx, wy, wz = grid_to_world(gx, gz)
                if abs(wx - fx) < 0.1 and abs(wz - fz) < 0.1:
                    food_pos = (gx, gz)
                    break
            if food_pos:
                break

    if food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        spawn_food()
    else:
        old_seg = snake_segments.pop()
        occupied.discard(old_seg)

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=grid_to_world(snake_segments[-1][0], snake_segments[-1][1]),
        color=color.rgb(0, 140, 0),
        shader=lit_with_shadows_shader
    )
    new_seg.y = 0.5
    snake_entities.append(new_seg)

    update_snake_visuals()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            for seg in snake_entities:
                destroy(seg)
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


def update():
    game_update()


init_game()
app.run()
