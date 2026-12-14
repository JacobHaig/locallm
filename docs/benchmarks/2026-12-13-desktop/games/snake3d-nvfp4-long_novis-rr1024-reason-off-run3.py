from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#1a3a1a'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#1a3a1a'),
        parent=grid_lines
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5,
                  color=color.orange, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.05), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
speed_level = 1
move_interval = 0.25


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    pos = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=pos,
                     color=color.from_hex('#00cc44'),
                     texture='white_cube')
        eye_l = Entity(model='sphere', scale=(0.2, 0.2, 0.2),
                       position=(pos[0] - 0.2, pos[1] + 0.25, pos[2] + 0.3),
                       color=color.black, parent=seg,
                       position_local=(-0.22, 0.28, 0.33))
        eye_r = Entity(model='sphere', scale=(0.2, 0.2, 0.2),
                       position=(pos[0] + 0.2, pos[1] + 0.25, pos[2] + 0.3),
                       color=color.black, parent=seg,
                       position_local=(0.22, 0.28, 0.33))
    else:
        seg = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=pos,
                     color=color.from_hex('#00aa33'),
                     texture='white_cube')
    return seg


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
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
    pos = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(pos[0], 0.5, pos[2]),
                         color=color.red, texture='white_cube')
    food_gx, food_gz = fx, fz


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level, move_interval
    global snake_segments, food_entity

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    speed_level = 1
    move_interval = SPEED_START

    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]

    for i, (gx, gz) in enumerate(snake_body):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    update_score()


def update_score():
    global speed_level
    score_text.text = f'Score: {score}'
    speed_level = score // 5 + 1
    speed_text.text = f'Speed: {speed_level}'


def input(key):
    global snake_direction, next_direction, game_over

    if key == 'r':
        if game_over:
            restart_game()
        return

    if game_over:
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
    global move_timer, snake_direction, next_direction, score
    global game_over, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    ate = (new_x == food_gx and new_z == food_gz)

    if ate:
        score += 1
        update_score()
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        move_interval = current_speed
        spawn_food()
    else:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        gx, gz = snake_body[i]
        pos = grid_to_world(gx, gz)
        seg.position = Vec3(pos)

    if food_entity:
        food_entity.y = 0.5 + sin(time.time() * 3) * 0.15
        food_entity.rotation_y += 90 * time.dt


snake_body = []
food_gx, food_gz = 0, 0
restart_game()

app.run()
