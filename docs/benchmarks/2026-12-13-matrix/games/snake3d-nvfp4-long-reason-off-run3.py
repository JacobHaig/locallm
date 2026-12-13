from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.003

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = []
half = GRID_SIZE * CELL_SIZE / 2
for i in range(GRID_SIZE + 1):
    offset = -half + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, offset),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.5
wall_thickness = 0.3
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=2.5, color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='', position=(0, -0.1), origin='center',
                    scale=1.5, color=color.yellow, font='Consolas', enabled=False)

snake_segments = []
snake_models = []
food_entity = None
snake_body = []
direction = (1, 0)
pending_direction = (1, 0)
move_timer = 0
move_delay = MOVE_DELAY_START
game_over = False
score = 0
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    c = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 50)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=(*[grid_to_world(gx, gz)[0], CELL_SIZE * 0.45, grid_to_world(gx, gz)[1]],),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        return
    pos = random.choice(free)
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.45, wz),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, direction, pending_direction, move_timer, move_delay
    global game_over, score, occupied, snake_segments, food_entity

    for e in snake_segments:
        destroy(e)
    snake_segments.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    move_timer = 0
    move_delay = MOVE_DELAY_START
    game_over = False
    score = 0
    occupied = set(snake_body)

    for i, (gx, gz) in enumerate(snake_body):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def input(key):
    global direction, pending_direction, game_over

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


def update(input):
    global move_timer, direction, pending_direction, move_delay
    global score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_delay:
        return

    move_timer = 0
    direction = pending_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - score * SPEED_INCREMENT)
        spawn_food()

    if not ate:
        tail = snake_body.pop()
        occupied.discard(tail)

    for i, e in enumerate(snake_segments):
        destroy(e)
    snake_segments.clear()

    for i, (gx, gz) in enumerate(snake_body):
        is_head = (i == 0)
        seg = create_snake_segment(gx, gz, is_head)
        snake_segments.append(seg)


init_game()
app.run()
