from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.rgb(30, 180, 80)
FOOD_COLOR = color.rgb(220, 50, 50)
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(40, 120, 60)
BG_COLOR = color.rgb(20, 20, 40)

window.color = BG_COLOR
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=floor,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(60, 140, 80)
    )
    Entity(
        parent=floor,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(60, 140, 80)
    )

wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas')
restart_text = Text(text='', position=(0, -0.12), scale=2, color=color.yellow, origin=(0, 0),
                    font='Consolas')

snake_segments = []
snake_models = []
food_entity = None
snake_body = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
base_speed = 0.25
current_speed = base_speed
move_timer = 0.0
food_pos = None


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wz = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(wx, CELL_SIZE * 0.4, wz),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_models, snake_body, direction, pending_direction
    global score, game_over, current_speed, move_timer, food_entity, food_pos

    for e in snake_models:
        destroy(e)
    snake_models.clear()
    snake_segments.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = base_speed
    move_timer = 0.0

    for i, (gx, gz) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gz)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425, wz),
            color=SNAKE_COLOR if i > 0 else color.rgb(20, 220, 100),
            shader=lit_with_shadows_shader
        )
        snake_models.append(seg)

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_snake_visuals():
    for i, seg in enumerate(snake_models):
        if i < len(snake_body):
            gx, gz = snake_body[i]
            wx, wz = grid_to_world(gx, gz)
            seg.position = (wx, CELL_SIZE * 0.425, wz)
            if i == 0:
                seg.color = color.rgb(20, 220, 100)
                seg.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                brightness = max(0.4, 1.0 - i * 0.02)
                seg.color = color.rgb(int(30 * brightness), int(180 * brightness), int(80 * brightness))
                seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)


def add_segment():
    gx, gz = snake_body[-1]
    snake_body.append((gx, gz))
    wx, wz = grid_to_world(gx, gz)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(wx, CELL_SIZE * 0.425, wz),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader
    )
    snake_models.append(seg)


def step():
    global direction, pending_direction, score, current_speed, food_pos

    direction = pending_direction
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

    if (new_x, new_z) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(0.06, base_speed - score * 0.008)
        speed_text.text = f'Speed: {1 + score // 3}'
        add_segment()
        spawn_food()
    else:
        snake_body.pop()

    update_snake_visuals()


def input(key):
    global direction, pending_direction

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        step()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.4 + sin(time.time() * 3) * 0.15


init_game()
app.run()
