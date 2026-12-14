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

camera.position = (0, 28, -18)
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

wall_color = color.from_hex('#8B4513')
wall_height = 0.6
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
]

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                             position=(pos, 0.01, 0), color=color.from_hex('#3a7a33')))
    grid_lines.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                             position=(0, 0.01, pos), color=color.from_hex('#3a7a33')))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas', origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), font='Consolas')
restart_text = Text(text='', position=(0, -0.1), scale=1.8, color=color.yellow,
                    origin=(0, 0), font='Consolas')
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5, color=color.light_gray,
                  origin=(1, 0), font='Consolas')

snake_segments = []
snake_direction = Direction(1, 0, 0)
next_direction = Direction(1, 0, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
move_interval = 1.0 / INITIAL_SPEED
current_speed = INITIAL_SPEED

snake_head_material = color.from_hex('#00cc44')
snake_body_material = color.from_hex('#009933')
food_material = color.from_hex('#ff2200')


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_snake():
    global snake_segments
    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_z),
            color=snake_head_material if i == 0 else snake_body_material,
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})


def spawn_food():
    global food_entity, food_position
    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=food_material,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def update_score():
    global score
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.1f}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def restart_game():
    global snake_segments, snake_direction, next_direction, food_entity, food_position
    global score, game_over, move_timer, move_interval, current_speed

    for seg in snake_segments:
        destroy(seg['entity'])
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = Direction(1, 0, 0)
    next_direction = Direction(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed

    game_over_text.text = ''
    restart_text.text = ''

    create_snake()
    spawn_food()
    update_score()


def add_segment():
    last = snake_segments[-1]
    gx, gz = last['grid']
    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=snake_body_material,
        shader=lit_with_shadows_shader
    )
    snake_segments.append({'entity': new_seg, 'grid': (gx, gz)})


def move_snake():
    global snake_direction, next_direction, food_position, score, current_speed, move_interval

    snake_direction = next_direction

    head = snake_segments[0]
    hx, hz = head['grid']
    nx = hx + int(snake_direction.x)
    nz = hz + int(snake_direction.z)

    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    for i, seg in enumerate(snake_segments):
        if seg['grid'] == (nx, nz):
            if i < len(snake_segments) - 1:
                end_game()
                return

    new_positions = [(nx, nz)] + [seg['grid'] for seg in snake_segments[:-1]]

    for i, seg in enumerate(snake_segments):
        seg['grid'] = new_positions[i]
        seg['entity'].position = grid_to_world(*new_positions[i])

    if (nx, nz) == food_position:
        score += 10
        add_segment()
        snake_segments[-1]['grid'] = (nx, nz)
        snake_segments[-1]['entity'].position = grid_to_world(nx, nz)

        current_speed = min(MAX_SPEED, current_speed + SPEED_INCREMENT)
        move_interval = 1.0 / current_speed

        spawn_food()
        update_score()


def input(key):
    global next_direction

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction(0, 0, -1):
            next_direction = Direction(0, 0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != Direction(0, 0, 1):
            next_direction = Direction(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction(-1, 0, 0):
            next_direction = Direction(1, 0, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction(1, 0, 0):
            next_direction = Direction(-1, 0, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


create_snake()
spawn_food()
update_score()

app.run()
