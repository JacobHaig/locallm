from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Entity(parent=camera, position=(0, 0, 1))

Direction3D = Entity(parent=camera, position=(0, 0, 1), rotation=(90, 0, 0))

Direction2D = Entity(parent=camera, position=(0, 0, 1), rotation=(90, 0, 0))

sky = Sky()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#1a3a1a')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

DirectionLight = Entity()
DirectionLight.model = None
dl = DirectionalLight()
dl.look_at((0, 0, 0))
dl.shadow = True

al = AmbientLight(color=color(0.4, 0.4, 0.5))

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.gray,
    font='Consolas'
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    origin=(0, 0),
    scale=3,
    color=color.red,
    font='Consolas'
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    origin=(0, 0),
    scale=2,
    color=color.yellow,
    font='Consolas'
)

snake_segments = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body_entities = []
food_entity = None


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gy, is_head=False):
    if is_head:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gy),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=e, model='sphere', scale=0.15, position=(-0.2, 0.15, 0.35), color=color.white)
        eye_r = Entity(parent=e, model='sphere', scale=0.15, position=(0.2, 0.15, 0.35), color=color.white)
        pupil_l = Entity(parent=eye_l, model='sphere', scale=0.08, position=(0, 0, 0.06), color=color.black)
        pupil_r = Entity(parent=eye_r, model='sphere', scale=0.08, position=(0, 0, 0.06), color=color.black)
    else:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gy),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fy),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, snake_body_entities, food_entity

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_y))

    for i, seg in enumerate(snake_segments):
        e = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_body_entities.append(e)

    spawn_food()
    update_score_text()
    game_over_text.text = ''
    restart_text.text = ''


def update_score_text():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.1f}'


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
        if snake_direction != (-1, 0):
            next_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)


def move_snake():
    global snake_segments, snake_direction, next_direction, score, game_over
    global move_timer, current_speed

    snake_direction = next_direction
    head_x, head_y = snake_segments[0]
    dx, dy = snake_direction
    new_head = (head_x + dx, head_y + dy)

    nx, ny = new_head

    if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    if new_head in snake_segments:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    ate = False
    if food_entity:
        food_pos = (round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5),
                    round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        if new_head == food_pos:
            ate = True

    snake_segments.insert(0, new_head)

    if ate:
        score += 1
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        update_score_text()
        spawn_food()
    else:
        snake_segments.pop()

    for i, e in enumerate(snake_body_entities):
        if i < len(snake_segments):
            e.position = grid_to_world(snake_segments[i][0], snake_segments[i][1])

    if ate:
        new_seg = create_snake_segment(snake_segments[-1][0], snake_segments[-1][1], is_head=False)
        snake_body_entities.append(new_seg)

    if len(snake_body_entities) > len(snake_segments):
        snake_body_entities = snake_body_entities[:len(snake_segments)]

    for i, e in enumerate(snake_body_entities):
        if i == 0:
            e.color = color.from_hex('#00cc44')
        else:
            t = i / max(len(snake_body_entities) - 1, 1)
            g = int(180 - t * 80)
            e.color = color(0, g / 255, 0.2)


def update(dt):
    global move_timer

    if game_over:
        return

    move_timer += dt
    interval = 1.0 / current_speed

    while move_timer >= interval:
        move_timer -= interval
        move_snake()
        if game_over:
            break

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 120
        food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


init_game()
app.run()
