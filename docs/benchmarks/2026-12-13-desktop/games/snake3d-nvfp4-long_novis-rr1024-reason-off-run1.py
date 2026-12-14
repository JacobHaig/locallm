from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))

wall_color = color.rgb(100, 60, 30)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), origin=(0, 0), scale=3, color=color.red,
                      font='VeraMono.ttf', enabled=False)
restart_text = Text(text='', position=(0, -0.1), origin=(0, 0), scale=1.8, color=color.yellow,
                    font='VeraMono.ttf', enabled=False)

snake_segments = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
speed = INITIAL_SPEED
move_timer = 0.0
game_over = False
snake_body_parent = Entity()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.35, z)


def create_snake():
    global snake_segments, direction, next_direction, score, speed, game_over, move_timer
    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x
        gz = start_z - i
        e = Entity(parent=snake_body_parent, model='cube', scale=(0.9, 0.7, 0.9),
                   position=grid_to_world(gx, gz),
                   color=color.rgb(0, 180, 0),
                   shader=lit_with_shadows_shader)
        snake_segments.append(e)

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    speed = INITIAL_SPEED
    game_over = False
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set()
    for seg in snake_segments:
        gx = int(round(seg.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gz = int(round(seg.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        occupied.add((gx, gz))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                         position=grid_to_world(fx, fz),
                         color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.grid_pos = (fx, fz)


def get_snake_grid_pos(seg):
    gx = int(round(seg.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    gz = int(round(seg.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    return (gx, gz)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def add_segment():
    last = snake_segments[-1]
    gx, gz = get_snake_grid_pos(last)
    new_seg = Entity(parent=snake_body_parent, model='cube', scale=(0.9, 0.7, 0.9),
                     position=grid_to_world(gx, gz),
                     color=color.rgb(0, 150, 0),
                     shader=lit_with_shadows_shader)
    snake_segments.append(new_seg)


def move_snake():
    global direction, next_direction, score, speed, food_entity

    direction = next_direction
    head = snake_segments[0]
    hx, hy, hz = head.position

    dx, dz = direction
    new_gx = int(round(hx / CELL_SIZE + GRID_SIZE / 2 - 0.5)) + dx
    new_gz = int(round(hz / CELL_SIZE + GRID_SIZE / 2 - 0.5)) + dz

    # Check wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    new_grid = (new_gx, new_gz)
    for seg in snake_segments:
        if get_snake_grid_pos(seg) == new_grid:
            end_game()
            return

    # Move all segments
    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        snake_segments[i].position = prev.position

    head.position = grid_to_world(new_gx, new_gz)

    # Check food
    if food_entity and food_entity.grid_pos == (new_gx, new_gz):
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        add_segment()
        spawn_food()


def update(input):
    global move_timer, next_direction

    if game_over:
        if held_keys['r']:
            create_snake()
        return

    # Input handling
    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= 1.0 / speed:
        move_timer = 0.0
        move_snake()

    # Rotate food for visual flair
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt


create_snake()
app.run()
