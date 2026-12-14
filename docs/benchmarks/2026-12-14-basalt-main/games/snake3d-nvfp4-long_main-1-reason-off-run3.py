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
AmbientLight(intensity=0.4)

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
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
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
    Entity(
        model='cube',
        position=pos,
        scale=scl,
        color=color.rgb(100, 60, 30),
        shader=lit_with_shadows_shader,
        collider='box'
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

speed_text = Text(
    text='Speed: 1.0x',
    position=(-0.85, 0.38),
    scale=1.2,
    color=color.yellow
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    scale=2.5,
    color=color.red,
    origin=(0, 0),
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    scale=1.5,
    color=color.white,
    origin=(0, 0),
    background=True
)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
current_speed = INITIAL_SPEED
move_timer = 0.0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        world_pos = grid_to_world(gx, gz)
        seg = Entity(
            model='cube',
            position=world_pos,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, gz)})


def get_snake_body():
    return [(seg['grid'][0], seg['grid'][1]) for seg in snake_segments]


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)

    occupied = set(get_snake_body())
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
    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def move_snake():
    global snake_direction, next_direction, score, game_over, current_speed, move_timer

    if game_over:
        return

    snake_direction = next_direction

    head = snake_segments[0]
    hx, hz = head['grid']
    dx, dz = snake_direction
    new_hx = hx + dx
    new_hz = hz + dz

    if new_hx < 0 or new_hx >= GRID_SIZE or new_hz < 0 or new_hz >= GRID_SIZE:
        end_game()
        return

    body = get_snake_body()
    if (new_hx, new_hz) in body[1:]:
        end_game()
        return

    ate = (new_hx == food_position[0] and new_hz == food_position[1])

    if not ate:
        tail = snake_segments.pop()
        destroy(tail['entity'])

    new_world = grid_to_world(new_hx, new_hz)
    head['entity'].position = new_world
    head['grid'] = (new_hx, new_hz)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed / INITIAL_SPEED:.1f}x'

        tx, tz = snake_segments[-1]['grid']
        dx2, dz2 = snake_direction
        new_tail_gx = tx - dx2
        new_tail_gz = tz - dz2

        if 0 <= new_tail_gx < GRID_SIZE and 0 <= new_tail_gz < GRID_SIZE:
            tail_world = grid_to_world(new_tail_gx, new_tail_gz)
            tail_seg = Entity(
                model='cube',
                position=tail_world,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            snake_segments.append({'entity': tail_seg, 'grid': (new_tail_gx, new_tail_gz)})

        spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg['entity'].color = color.rgb(150, 0, 0)


def restart_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global current_speed, move_timer, food_entity, food_position

    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_timer = 0.0

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    game_over_text.text = ''
    restart_text.text = ''

    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time() * 3))


create_snake()
spawn_food()

app.run()
