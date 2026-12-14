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

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 100, 34),
    shader=lit_with_shadows_shader,
    receive_cull_backface=False
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(80, 80, 80)

wall_north = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    y=wall_height / 2,
    z=GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2,
    color=wall_color,
    shader=lit_with_shadows_shader
)
wall_south = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    y=wall_height / 2,
    z=-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2,
    color=wall_color,
    shader=lit_with_shadows_shader
)
wall_east = Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    y=wall_height / 2,
    x=GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2,
    color=wall_color,
    shader=lit_with_shadows_shader
)
wall_west = Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    y=wall_height / 2,
    x=-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2,
    color=wall_color,
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 120, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        y=0.01,
        x=pos,
        color=grid_line_color
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        y=0.01,
        z=pos,
        color=grid_line_color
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

snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0
snake_start = GRID_SIZE // 2


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        wx, wz = grid_to_world(pos[0], pos[1])
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.4, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    seg_color = color.rgb(0, 200, 0) if not is_head else color.rgb(0, 255, 80)
    scale = CELL_SIZE * 0.9
    ent = Entity(
        model='cube',
        scale=(scale, scale, scale),
        position=(wx, scale / 2, wz),
        color=seg_color,
        shader=lit_with_shadows_shader
    )
    return ent


def init_game():
    global snake_body, snake_entities, direction, next_direction
    global score, game_over, speed, move_timer, food_entity

    snake_body = []
    for ent in snake_entities:
        destroy(ent)
    snake_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = snake_start
    start_z = snake_start
    for i in range(3):
        snake_body.append((start_x - i, start_z))

    for i, seg in enumerate(snake_body):
        ent = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_entities.append(ent)

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def game_over_screen():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update(dt):
    global direction, next_direction, score, speed, move_timer, game_over

    if game_over:
        return

    move_timer += dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0

    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        game_over_screen()
        return

    if (new_x, new_z) in snake_body:
        game_over_screen()
        return

    snake_body.insert(0, (new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)

    if food_entity:
        fx = food_entity.x
        fz = food_entity.z
        if abs(wx - fx) < 0.1 and abs(wz - fz) < 0.1:
            score += 1
            score_text.text = f'Score: {score}'
            speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
            spawn_food()
        else:
            removed = snake_body.pop()
            if snake_entities:
                destroy(snake_entities.pop())

    head_ent = create_snake_segment(new_x, new_z, is_head=True)
    snake_entities.insert(0, head_ent)

    if len(snake_entities) > 1:
        old_head = snake_entities[1]
        old_head.color = color.rgb(0, 200, 0)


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
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


init_game()
app.run()
