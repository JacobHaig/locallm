from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50),
        unlit=True
    )
    v_line = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50),
        unlit=True
    )

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=color.rgb(100, 60, 30),
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.rgb(100, 60, 30),
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.rgb(100, 60, 30),
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.rgb(100, 60, 30),
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0),
        shader=lit_with_shadows_shader
    )
    return seg


def spawn_food():
    global food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fz)


def init_game():
    global snake_segments, snake_entities, direction, next_direction, score
    global game_over, speed, move_timer, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_entities.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    speed_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    for e in snake_entities:
        e.color = color.rgb(150, 50, 50)


def check_direction(key):
    global next_direction
    if game_over:
        return
    if key == 'up' or key == 'w':
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key == 'down' or key == 's':
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key == 'left' or key == 'a':
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key == 'right' or key == 'd':
        if direction != (-1, 0):
            next_direction = (1, 0)


def input(key):
    if key == 'r':
        init_game()
        return
    check_direction(key)


def update(input):
    global direction, next_direction, score, speed, move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0
    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    # Wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    # Self collision (exclude tail if not growing)
    new_pos = (new_x, new_z)
    tail = snake_segments[-1]
    will_eat = (new_pos == food_entity.food_pos)

    for i, seg in enumerate(snake_segments):
        if seg == new_pos:
            if i == len(snake_segments) - 1 and not will_eat:
                continue
            end_game()
            return

    # Move snake
    occupied.discard(tail)
    snake_segments.insert(0, new_pos)
    occupied.add(new_pos)

    if will_eat:
        score += 10
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {speed:.1f}'
        spawn_food()
    else:
        snake_segments.pop()

    # Update visuals
    for i, (gx, gz) in enumerate(snake_segments):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(gx, gz)
        else:
            seg = create_snake_segment(gx, gz, is_head=(i == 0))
            snake_entities.append(seg)

    # Remove extra entities if needed
    while len(snake_entities) > len(snake_segments):
        destroy(snake_entities.pop())

    # Update head color
    if snake_entities:
        snake_entities[0].color = color.lerp(color.rgb(0, 220, 0), color.white, 0.3)

    # Animate food
    if food_entity:
        food_entity.y = 0.4 + 0.15 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
