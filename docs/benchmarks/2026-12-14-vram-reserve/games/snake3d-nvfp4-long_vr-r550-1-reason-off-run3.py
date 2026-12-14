from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
               position=(0, 0.01, pos), color=color.rgb(50, 120, 50))
    v = Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
               position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))

wall_color = color.rgb(100, 70, 40)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.5),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.5),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5,
                  color=color.yellow, origin=(1, 0))

snake_segments = []
snake_material = lit_with_shadows_shader
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def spawn_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        wx, wy, wz = grid_to_world(gx, start_z)
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                     position=(wx, wy, wz), color=color.rgb(0, 180, 0),
                     shader=snake_material)
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    wx, wy, wz = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, 0.4, wz), color=color.rgb(220, 30, 30),
                         shader=snake_material)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    game_over_text.enabled = True


def restart():
    global direction, next_direction, score, game_over, current_speed, move_interval
    global food_entity, game_over_text
    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)
        food_entity = None
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    spawn_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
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


def update(input):
    global direction, next_direction, score, game_over, move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_gx = head['grid'][0] + direction[0]
    new_gz = head['grid'][1] + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg['grid'] == (new_gx, new_gz):
            end_game()
            return

    ate = False
    if food_entity and (new_gx, new_gz) == (food_entity.grid_pos if hasattr(food_entity, 'grid_pos') else None):
        ate = True

    food_grid = None
    if food_entity:
        fx = int(round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        fz = int(round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        food_grid = (fx, fz)

    ate = (food_grid == (new_gx, new_gz))

    new_wx, new_wy, new_wz = grid_to_world(new_gx, new_gz)

    if ate:
        wx, wy, wz = grid_to_world(new_gx, new_gz)
        new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                         position=(wx, wy, wz), color=color.rgb(0, 160, 0),
                         shader=snake_material)
        snake_segments.append({'entity': new_seg, 'grid': (new_gx, new_gz)})
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()

    tail_seg = snake_segments.pop()
    destroy(tail_seg['entity'])

    new_head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                      position=(new_wx, new_wy, new_wz), color=color.rgb(30, 220, 30),
                      shader=snake_material)
    snake_segments.insert(0, {'entity': new_head, 'grid': (new_gx, new_gz)})

    if food_entity:
        food_entity.y = 0.4 + abs(sin(time.real_time * 3)) * 0.15
        food_entity.rotation_y += 90 * time.dt


spawn_snake()
spawn_food()

app.run()
