from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_DEC = 0.004

# Lighting
Entity('directional_light', position=(0, 20, 10), rotation=(50, -30, 0),
       light_type='directional', shadows=True)
EditorCamera()
Camera.position = (0, 22, -16)
Camera.rotation = (55, 0, 0)
Camera.fov = 50

# Board
Board = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               position=(0, -0.01, 0), color=color.from_hex('#2d5a27'),
               texture_scale=(GRID, GRID))

# Checkerboard tiles
for x in range(GRID):
    for z in range(GRID):
        wx = (x - GRID / 2 + 0.5) * CELL
        wz = (z - GRID / 2 + 0.5) * CELL
        c = color.from_hex('#3a7a32') if (x + z) % 2 == 0 else color.from_hex('#347030')
        Entity(model='plane', scale=(CELL, 1, CELL), position=(wx, 0, wz), color=c)

# Walls
wall_h = 0.6
wall_c = color.from_hex('#5c3a1a')
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2), position=(0, wall_h / 2, half + 0.1), color=wall_c)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2), position=(0, wall_h / 2, -half - 0.1), color=wall_c)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4), position=(half + 0.1, wall_h / 2, 0), color=wall_c)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4), position=(-half - 0.1, wall_h / 2, 0), color=wall_c)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=4, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=2,
                    color=color.orange, origin=(0, 0), enabled=False)

# Game state
snake_segments = []
snake_models = []
food_entity = None
direction = (1, 0)
pending_dir = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    return ((gx - GRID / 2 + 0.5) * CELL, 0.25, (gz - GRID / 2 + 0.5) * CELL)


def spawn_food():
    global food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=grid_to_world(*pos),
                         color=color.from_hex('#ff2222'))
    food_entity.animate_scale(0.85, duration=0.4, repeat=-1)


def add_segment(gx, gz, is_head=False):
    wp = grid_to_world(gx, gz)
    c = color.from_hex('#00cc44') if is_head else color.from_hex('#009933')
    e = Entity(model='cube', scale=(0.85, 0.5, 0.85), position=wp, color=c)
    snake_models.append(e)
    snake_segments.append((gx, gz))
    occupied.add((gx, gz))


def init_game():
    global snake_segments, snake_models, food_entity, direction, pending_dir
    global score, game_over, move_timer, current_speed, occupied

    for m in snake_models:
        destroy(m)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_models = []
    occupied = set()
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):
        add_segment(start_x - i, start_z, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for m in snake_models:
        m.color = color.from_hex('#884444')
    if food_entity:
        food_entity.color = color.gray


def update():
    global move_timer, current_speed

    if game_over:
        if held_keys['r']:
            init_game()
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        step()


def step():
    global direction, pending_dir, score, current_speed

    direction = pending_dir
    hx, hz = snake_segments[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # Wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    # Self collision (tail will move away unless eating)
    will_eat = (nx, nz) == snake_segments[-1] or (nx, nz) == food_entity.position
    check = snake_segments[:-1] if not will_eat else snake_segments
    if (nx, nz) in check:
        end_game()
        return

    # Move: add new head
    add_segment(nx, nz, is_head=True)

    # Check food
    if (nx, nz) in [(int(food_entity.x / CELL + GRID / 2 - 0.5),
                      int(food_entity.z / CELL + GRID / 2 - 0.5))]:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_DEC)
        speed_text.text = f'Speed: {1.0 / current_speed:.1f}'
        spawn_food()
    else:
        # Remove tail
        tx, tz = snake_segments.pop()
        tail_model = snake_models.pop()
        occupied.discard((tx, tz))
        destroy(tail_model)

    # Update head color
    if snake_models:
        snake_models[-1].color = color.from_hex('#00cc44')
    if len(snake_models) > 1:
        snake_models[-2].color = color.from_hex('#009933')


def input(key):
    global pending_dir
    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_dir = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_dir = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_dir = (1, 0)


init_game()
app.run()
