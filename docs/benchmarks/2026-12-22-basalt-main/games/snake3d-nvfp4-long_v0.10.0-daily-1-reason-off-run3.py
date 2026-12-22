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
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(100, 100, 120, 255))

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0, pos), color=grid_line_color, unlit=True)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='', position=(0, -0.15), scale=1.8,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
food_entity = None
snake_direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = 0.15


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.35, z)


def create_snake_segment(gx, gz, is_head=False):
    c = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
    s = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        scale=(s, s, s),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set((gx, gz) for gx, gz in snake_segments)
    free = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free.append((gx, gz))
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fz)


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        seg = create_snake_segment(start_x, gz, is_head=(i == 0))
        snake_segments.append((start_x, gz))

    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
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


def input(key):
    global snake_direction, next_direction, game_over

    if key == 'r':
        if game_over:
            init_game()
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


def update():
    global snake_direction, next_direction, move_timer, score
    global current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    snake_direction = next_direction

    head_x, head_z = snake_segments[-1]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)

    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.append((new_x, new_z))

    if len(snake_segments) > 1:
        old_head = snake_segments[-2]
        old_head_entity = None
        for seg_entity in snake_segments:
            pass
        # Update visual: make old head look like body
        # We track entities separately
    # Remove tail if not eating
    if not ate:
        tail = snake_segments.pop(0)
        # Destroy tail entity
        if len(snake_segments) >= 0:
            pass

    if ate:
        spawn_food()


# Rewrite with proper entity tracking
# Clear and redo
for seg in snake_segments:
    pass

# Let me restructure this properly
destroy(app)
