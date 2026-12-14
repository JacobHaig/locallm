from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.04, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, -0.04, pos), color=grid_line_color)

wall_color = color.from_hex('#8b4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin=(0, 0),
                      scale=3, color=color.red, font='Consolas')
restart_text = Text(text='', position=(0, -0.15), origin=(0, 0),
                    scale=1.8, color=color.yellow, font='Consolas')

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=e, model='sphere', scale=0.15,
                       position=(-0.2, 0.15, -0.35), color=color.black)
        eye_r = Entity(parent=e, model='sphere', scale=0.15,
                       position=(0.2, 0.15, -0.35), color=color.black)
    else:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz),
        color=color.from_hex('#ff3333'),
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def init_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity
    global snake_segments

    for e in snake_segments:
        destroy(e)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED

    for i, (gx, gz) in enumerate(snake_body):
        snake_segments.append(create_snake_segment(gx, gz, is_head=(i == 0)))

    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_snake_visuals():
    for i, seg in enumerate(snake_segments):
        gx, gz = snake_body[i]
        target = grid_to_world(gx, gz)
        seg.position = Vec3(target[0], seg.y, target[2])


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        if game_over:
            init_game()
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


def update():
    global direction, next_direction, snake_body, score, game_over
    global move_timer, move_interval, food_entity, snake_segments

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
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
    if food_entity:
        fx = int((food_entity.position.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        fz = int((food_entity.position.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        if (new_x, new_z) == (fx, fz):
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        new_seg = create_snake_segment(snake_body[-1][0], snake_body[-1][1])
        snake_segments.append(new_seg)
        spawn_food()
        move_interval = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
    else:
        snake_body.pop()

    update_snake_visuals()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
