from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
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
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03), position=(0, 0.01, pos), color=grid_line_color)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_color = color.rgb(100, 60, 30)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white,
                  font='Data/PressStart2P-Regular.ttf' if hasattr(Text, 'font') else None)
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.0, color=color.gray)

game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), anchor_v='center')
restart_text = Text(text='', position=(0, -0.1), scale=1.2, color=color.yellow, origin=(0, 0), anchor_v='center')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
speed = INITIAL_SPEED
move_timer = 0.0
game_active = True
game_started = False

start_text = Text(text='Press any arrow key or WASD to start', position=(0, 0), scale=1.5,
                  color=color.white, origin=(0, 0), anchor_v='center')


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gz = start_z
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, gz)})


def get_snake_grid():
    return [seg['grid'] for seg in snake_segments]


def spawn_food():
    global food_entity, food_position
    occupied = set(get_snake_grid())
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def reset_game():
    global snake_segments, snake_direction, next_direction, food_entity, food_position
    global score, speed, move_timer, game_active, game_started
    global start_text, game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg['entity'])
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    speed = INITIAL_SPEED
    move_timer = 0.0
    game_active = True
    game_started = False

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    game_over_text.text = ''
    restart_text.text = ''
    start_text.enabled = True

    create_snake()
    spawn_food()


def game_over():
    global game_active, game_over_text, restart_text
    game_active = False
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_direction(new_dir):
    global next_direction, game_started, start_text
    opposite = (-snake_direction[0], -snake_direction[1])
    if new_dir != opposite:
        next_direction = new_dir
    if not game_started:
        game_started = True
        start_text.enabled = False


def input(key):
    if key in ('up arrow', 'w'):
        update_direction((0, 1))
    elif key in ('down arrow', 's'):
        update_direction((0, -1))
    elif key in ('left arrow', 'a'):
        update_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        update_direction((1, 0))
    elif key == 'r':
        reset_game()


def move_snake():
    global snake_direction, next_direction, score, speed, food_position, food_entity
    global game_active

    snake_direction = next_direction
    head = snake_segments[0]['grid']
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over()
        return

    # Check self collision (exclude tail which will move)
    body_grids = [seg['grid'] for seg in snake_segments[:-1]]
    if new_head in body_grids:
        game_over()
        return

    # Add new segment at head
    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(*new_head),
        color=color.rgb(0, 200, 0),
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, {'entity': new_seg, 'grid': new_head})

    # Check food
    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {speed / INITIAL_SPEED:.1f}x'
        spawn_food()
    else:
        # Remove tail
        tail = snake_segments.pop()
        destroy(tail['entity'])

    # Update positions and colors
    for i, seg in enumerate(snake_segments):
        seg['entity'].position = grid_to_world(*seg['grid'])
        if i == 0:
            seg['entity'].color = color.rgb(0, 220, 0)
        else:
            shade = max(80, 180 - i * 3)
            seg['entity'].color = color.rgb(0, shade, 0)


def update(delta_time):
    global move_timer, game_active

    if not game_active or not game_started:
        return

    move_timer += delta_time
    interval = 1.0 / speed

    while move_timer >= interval:
        move_timer -= interval
        if game_active:
            move_snake()

    # Rotate food for visual effect
    if food_entity and food_entity.enabled:
        food_entity.rotation_y += 90 * delta_time


reset_game()
app.run()
