from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4),
       position=(0, wall_height / 2, half + 0.2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4),
       position=(0, wall_height / 2, -half - 0.2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
paused = False


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gy, is_head=False):
    if is_head:
        col = color.from_hex('#00cc00')
    else:
        col = color.from_hex('#009900')
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=col,
        shader=lit_with_shadows_shader
    )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(food_pos[0], food_pos[1]),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_y))

    for i, (gx, gy) in enumerate(snake_segments):
        create_snake_segment(gx, gy, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    speed_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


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
            next_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (-1, 0)


def update(input):
    global direction, next_direction, move_timer, current_speed
    global score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_y = snake_segments[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_y))

    ate = False
    if (new_x, new_y) == food_pos:
        score += 1
        ate = True
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'

    if not ate:
        snake_segments.pop()

    for seg_entity in snake_segments:
        destroy(seg_entity)
    snake_segments = []

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gy = start_y
        snake_segments.append((gx, gy))

    head_x, head_y = snake_segments[0]
    snake_segments.insert(0, (new_x, new_y))

    if not ate:
        snake_segments.pop()

    for seg_entity in snake_segments:
        destroy(seg_entity)
    snake_segments = []

    for i in range(3):
        gx = start_x - i
        gy = start_y
        snake_segments.append((gx, gy))

    snake_segments.insert(0, (new_x, new_y))
    if not ate:
        snake_segments.pop()

    for i, (gx, gy) in enumerate(snake_segments):
        create_snake_segment(gx, gy, is_head=(i == 0))

    if ate:
        spawn_food()


init_game()
app.run()
