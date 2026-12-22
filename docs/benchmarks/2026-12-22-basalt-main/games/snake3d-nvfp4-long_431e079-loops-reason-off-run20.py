from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Entity(parent=camera, ui=True)

Directionlit_with_shadows_shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=grid_line_color
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
        position=(0, 0.01, pos),
        color=grid_line_color
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3), position=(0, wall_height / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3), position=(0, wall_height / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(half + 0.15, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(-half - 0.15, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    parent=Direction
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    origin=(0, 0),
    scale=3,
    color=color.red,
    parent=Direction
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    origin=(0, 0),
    scale=2,
    color=color.orange,
    parent=Direction
)

snake_segments = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
grow_pending = 0


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=seg, model='sphere', scale=0.15, position=(-0.2, 0.15, 0.3), color=color.black)
        eye_r = Entity(parent=seg, model='sphere', scale=0.15, position=(0.2, 0.15, 0.3), color=color.black)
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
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
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.grid_x = fx
    food_entity.grid_z = fz


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, grow_pending, food_entity

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED
    grow_pending = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update():
    global move_timer, current_speed, score, game_over, grow_pending, next_direction, snake_direction

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0

        snake_direction = next_direction

        head = snake_segments[0]
        dx, dz = snake_direction
        new_gx = head.grid_x + dx
        new_gz = head.grid_z + dz

        if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
            end_game()
            return

        for seg in snake_segments:
            if seg.grid_x == new_gx and seg.grid_z == new_gz:
                end_game()
                return

        snake_segments.insert(0, create_snake_segment(new_gx, new_gz, is_head=True))

        if len(snake_segments) > 1:
            old_head = snake_segments[1]
            old_head.color = color.from_hex('#009933')
            for child in old_head.children:
                destroy(child)

        ate = False
        if food_entity and new_gx == food_entity.grid_x and new_gz == food_entity.grid_z:
            ate = True
            score += 1
            score_text.text = f'Score: {score}'
            grow_pending += 1
            current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
            spawn_food()

        if grow_pending > 0:
            grow_pending -= 1
        else:
            tail = snake_segments.pop()
            destroy(tail)


def input(key):
    global next_direction, game_over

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
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
