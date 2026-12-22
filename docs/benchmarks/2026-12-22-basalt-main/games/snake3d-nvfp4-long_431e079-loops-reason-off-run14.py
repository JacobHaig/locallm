from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a32')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.orange)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
game_over = False
score = 0
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                     position=(wx, CELL_SIZE * 0.35, wz),
                     color=color.from_hex('#00cc44'),
                     shader=lit_with_shadows_shader)
        eye_l = Entity(model='sphere', scale=0.15, position=(wx - 0.2, CELL_SIZE * 0.55, wz + 0.25),
                       color=color.white, parent=seg)
        eye_r = Entity(model='sphere', scale=0.15, position=(wx + 0.2, CELL_SIZE * 0.55, wz + 0.25),
                       color=color.white, parent=seg)
        pupil_l = Entity(model='sphere', scale=0.08, position=(wx - 0.2, CELL_SIZE * 0.55, wz + 0.32),
                         color=color.black, parent=seg)
        pupil_r = Entity(model='sphere', scale=0.08, position=(wx + 0.2, CELL_SIZE * 0.55, wz + 0.32),
                         color=color.black, parent=seg)
    else:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                     position=(wx, CELL_SIZE * 0.3, wz),
                     color=color.from_hex('#009933'),
                     shader=lit_with_shadows_shader)
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_positions)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    wx, wz = grid_to_world(*food_pos)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.5, wz),
                         color=color.red,
                         shader=lit_with_shadows_shader)


def init_game():
    global snake_segments, direction, next_direction, food_entity, food_pos
    global game_over, score, move_timer, current_speed, snake_positions
    global game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)
    game_over = False
    score = 0
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_positions = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]

    for i, (gx, gz) in enumerate(snake_positions):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#666666')


def update():
    global direction, next_direction, move_timer, game_over, score
    global current_speed, food_pos, food_entity

    if game_over:
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    direction = next_direction

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    head_x, head_z = snake_positions[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_positions:
        end_game()
        return

    snake_positions.insert(0, (new_x, new_z))

    ate = False
    if (new_x, new_z) == food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'

    if not ate:
        snake_positions.pop()
        old_seg = snake_segments.pop()
        destroy(old_seg)

    wx, wz = grid_to_world(new_x, new_z)

    if len(snake_segments) > 0:
        head_seg = snake_segments[0]
        head_seg.color = color.from_hex('#009933')
        head_seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85)
        head_seg.position = (wx, CELL_SIZE * 0.3, wz)

    new_head = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.insert(0, new_head)

    if len(snake_segments) > 1:
        snake_segments[-1].color = color.from_hex('#009933')

    if ate:
        spawn_food()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt / current_speed
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * sin(time.time() * 3)


def input(key):
    global game_over
    if key == 'r':
        init_game()


init_game()
app.run()
