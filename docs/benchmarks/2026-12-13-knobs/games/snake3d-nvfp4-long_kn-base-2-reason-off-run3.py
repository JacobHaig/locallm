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
Direction = Vec3

snake_segments = []
snake_models = []
food_model = None
food_pos = (0, 0)
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None
direction_changed = False

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(34, 85, 34),
               shader=lit_with_shadows_shader)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    h_line = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
                    position=(0, -0.49, pos), color=color.rgb(50, 120, 50))
    v_line = Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
                    position=(pos, -0.49, 0), color=color.rgb(50, 120, 50))

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

wall_n = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                position=(0, wall_height / 2 - 0.5, half + wall_thickness / 2), color=color.rgb(100, 60, 30),
                shader=lit_with_shadows_shader)
wall_s = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                position=(0, wall_height / 2 - 0.5, -half - wall_thickness / 2), color=color.rgb(100, 60, 30),
                shader=lit_with_shadows_shader)
wall_e = Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                position=(half + wall_thickness / 2, wall_height / 2 - 0.5, 0), color=color.rgb(100, 60, 30),
                shader=lit_with_shadows_shader)
wall_w = Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                position=(-half - wall_thickness / 2, wall_height / 2 - 0.5, 0), color=color.rgb(100, 60, 30),
                shader=lit_with_shadows_shader)

Direction = Vec3


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0, wz)


def create_snake_segment(gx, gz, is_head=False):
    wx, wy, wz = grid_to_world(gx, gz)
    col = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 50)
    scale = 0.9 if is_head else 0.85
    model = Entity(model='cube', scale=(scale, scale, scale),
                   position=(wx, wy, wz), color=col,
                   shader=lit_with_shadows_shader)
    return model


def create_food(gx, gz):
    wx, wy, wz = grid_to_world(gx, gz)
    model = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                   position=(wx, wy + 0.1, wz), color=color.red,
                   shader=lit_with_shadows_shader)
    return model


def spawn_food():
    global food_model, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        food_pos = random.choice(free_cells)
        if food_model:
            destroy(food_model)
        food_model = create_food(food_pos[0], food_pos[1])


def init_game():
    global snake_segments, snake_models, direction, next_direction, score
    global game_over, move_timer, current_speed, direction_changed
    global food_model, food_pos

    for m in snake_models:
        destroy(m)
    if food_model:
        destroy(food_model)

    snake_segments = []
    snake_models = []
    direction = (1, 0)
    next_direction = (1, 0)
    direction_changed = False
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        snake_segments.append((start_x - i, start_z))

    for i, seg in enumerate(snake_segments):
        model = create_snake_segment(seg[0], seg[1], is_head=(i == 0))
        snake_models.append(model)

    spawn_food()
    update_score_text()
    if game_over_text:
        game_over_text.enabled = False
    if restart_text:
        restart_text.enabled = False


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45),
                      origin=(-0.5, 0.5), scale=2, color=color.white)


def get_input_direction(key):
    if key in ('w', 'up'):
        return (0, 1)
    elif key in ('s', 'down'):
        return (0, -1)
    elif key in ('a', 'left'):
        return (-1, 0)
    elif key in ('d', 'right'):
        return (1, 0)
    return None


def input(key):
    global direction, next_direction, game_over, direction_changed

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    new_dir = get_input_direction(key)
    if new_dir:
        opposite = (-direction[0], -direction[1])
        if new_dir != opposite:
            next_direction = new_dir
            direction_changed = True


def move_snake():
    global direction, next_direction, score, game_over, current_speed, direction_changed

    direction = next_direction
    direction_changed = False

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        trigger_game_over()
        return

    if (new_x, new_z) in snake_segments:
        trigger_game_over()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if (new_x, new_z) == food_pos:
        ate = True
        score += 1
        update_score_text()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)

    if not ate:
        snake_segments.pop()

    for i, model in enumerate(snake_models):
        wx, wy, wz = grid_to_world(snake_segments[i][0], snake_segments[i][1])
        model.position = (wx, wy, wz)

    if ate:
        new_model = create_snake_segment(snake_segments[-1][0], snake_segments[-1][1], is_head=False)
        snake_models.append(new_model)
        spawn_food()


def trigger_game_over():
    global game_over, game_over_text, restart_text
    game_over = True

    for model in snake_models:
        model.color = color.rgb(150, 30, 30)

    global game_over_text
    if game_over_text:
        destroy(game_over_text)
    game_over_text = Text(text='GAME OVER', position=(0, 0.1), origin='center',
                          scale=3, color=color.red, bold=True)

    global restart_text
    if restart_text:
        destroy(restart_text)
    restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                        scale=1.5, color=color.white)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_model:
        food_model.rotation.y += 90 * time.dt
        food_model.rotation.x += 45 * time.dt


init_game()
app.run()
