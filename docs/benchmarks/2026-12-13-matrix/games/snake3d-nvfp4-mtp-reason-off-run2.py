from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_line_mat = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_mat)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_mat)

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.0,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
paused = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    c = color.lime if is_head else color.rgb(0, 180, 0)
    s = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        scale=(s, s, s),
        position=(wx, s / 2, wz),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_position = random.choice(free)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.8, 0.8, 0.8),
        position=(wx, 0.5, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity
    global food_position

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    for i in range(3):
        gz = start_z - i
        snake_segments.append((start_x, gz))

    for idx, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    spawn_food()
    update_ui()
    game_over_text.enabled = False


def update_ui():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.3f}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def move_snake():
    global snake_segments, snake_direction, next_direction
    global score, current_speed, food_position

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    if (new_x, new_z) == food_position:
        score += 1
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        spawn_food()
    else:
        snake_segments.pop()

    for seg_entity in snake_segments:
        destroy(seg_entity)
    snake_segments = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    for i in range(3):
        gz = start_z - i
        snake_segments.append((start_x, gz))

    for idx, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    spawn_food()
    update_ui()
    game_over_text.enabled = False


def move_snake():
    global snake_segments, snake_direction, next_direction
    global score, current_speed, food_position

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if (new_x, new_z) == food_position:
        score += 1
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        spawn_food()
        ate = True
    else:
        snake_segments.pop()

    for seg_entity in snake_segments:
        destroy(seg_entity)
    snake_segments = []

    for idx, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    update_ui()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


init_game()
app.run()
