from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        parent=grid_lines,
        color=color.rgb(28, 100, 28)
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        parent=grid_lines,
        color=color.rgb(28, 100, 28)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
game_over = False
score = 0
move_timer = 0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.rgb(0, 200, 50),
            shader=lit_with_shadows_shader
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.rgb(0, 160, 50),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s.x, s.z) for s in snake_grid)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    wx, wz = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


snake_grid = []


def init_game():
    global snake_segments, snake_grid, direction, next_direction
    global game_over, score, move_timer, current_speed, move_interval
    global food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_grid = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_grid.append((gx, start_z))
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_segments.append(seg)

    direction = (1, 0)
    next_direction = (1, 0)
    game_over = False
    score = 0
    move_timer = 0
    current_speed = SPEED_START
    move_interval = SPEED_START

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


def update_snake():
    global direction, next_direction, score, move_interval, current_speed

    direction = next_direction

    head = snake_grid[0]
    new_x = head[0] + direction[0]
    new_z = head[1] + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_grid:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    snake_grid.insert(0, (new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)
    head_seg = create_snake_segment(new_x, new_z, is_head=True)

    if len(snake_segments) > 0:
        old_head = snake_segments[0]
        old_head.color = color.rgb(0, 160, 50)
        old_head.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)
        old_head.y = CELL_SIZE * 0.3

    snake_segments.insert(0, head_seg)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        move_interval = current_speed
        spawn_food()
    else:
        snake_grid.pop()
        old_seg = snake_segments.pop()
        destroy(old_seg)


def input(key):
    global next_direction, game_over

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
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
