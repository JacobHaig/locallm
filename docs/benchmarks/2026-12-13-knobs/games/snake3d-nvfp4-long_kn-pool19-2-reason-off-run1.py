from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        x=pos,
        y=0.01,
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        z=pos,
        y=0.01,
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_color = color.rgb(100, 60, 30)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), y=wall_height / 2, z=half + 0.1, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), y=wall_height / 2, z=-half - 0.1, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), x=half + 0.1, y=wall_height / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), x=-half - 0.1, y=wall_height / 2, color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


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
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(wx, CELL_SIZE * 0.4, wz),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )


def add_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    seg_color = color.rgb(0, 200, 80) if not is_head else color.rgb(0, 255, 120)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.45, wz),
        color=seg_color,
        shader=lit_with_shadows_shader
    )
    seg.grid_x = gx
    seg.grid_z = gz
    snake_segments.append(seg)
    return seg


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    add_segment(start_x, start_z, is_head=True)
    add_segment(start_x - 1, start_z)
    add_segment(start_x - 2, start_z)

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def move_snake():
    global snake_direction, next_direction, score, move_interval, current_speed

    snake_direction = next_direction
    head = snake_segments[0]
    dx, dz = snake_direction
    new_gx = head.grid_x + dx
    new_gz = head.grid_z + dz

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for s in snake_segments:
        if s.grid_x == new_gx and s.grid_z == new_gz:
            end_game()
            return

    ate = False
    if food_entity:
        fx = int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        fz = int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        if new_gx == fx and new_gz == fz:
            ate = True

    if not ate:
        tail = snake_segments.pop()
        destroy(tail)

    new_head = add_segment(new_gx, new_gz, is_head=True)

    for s in snake_segments[1:]:
        s.color = color.rgb(0, 200, 80)
    new_head.color = color.rgb(0, 255, 120)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed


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


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.4 + abs(sin(time.time() * 3)) * 0.2


init_game()
app.run()
