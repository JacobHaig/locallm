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
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(color=color.gray(0.4))

Entity.model = Mesh()
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.hex('2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=color.hex('3a7a33'), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=color.hex('3a7a33'), parent=grid_lines)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=color.hex('8B4513')),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.hex('8B4513')),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.hex('8B4513')),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.hex('8B4513')),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.yellow, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.4), scale=1.5,
                    color=color.white, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
grow_pending = 0
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake_segment(gx, gz, is_head=False):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=color.hex('00cc44') if is_head else color.hex('00aa33'),
        texture='white_cube'
    )
    return seg


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz),
        color=color.red,
        texture='white_cube'
    )
    food_entity.grid_x = fx
    food_entity.grid_z = fz


def init_game():
    global snake_segments, direction, next_direction, grow_pending
    global score, game_over, current_speed, move_timer, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (1, 0)
    next_direction = (1, 0)
    grow_pending = 0
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0

    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.hex('666666')


def update(dt):
    global direction, next_direction, grow_pending, score
    global game_over, current_speed, move_timer

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return
    move_timer = 0

    direction = next_direction

    head = snake_segments[0]
    new_gx = head.grid_x + direction[0]
    new_gz = head.grid_z + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_gx and seg.grid_z == new_gz:
            end_game()
            return

    ate = False
    if food_entity and new_gx == food_entity.grid_x and new_gz == food_entity.grid_z:
        ate = True

    new_head = create_snake_segment(new_gx, new_gz, is_head=True)
    new_head.grid_x = new_gx
    new_head.grid_z = new_gz
    snake_segments[0].color = color.hex('00aa33')
    snake_segments.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        grow_pending += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()

    if grow_pending > 0:
        grow_pending -= 1
    else:
        tail = snake_segments.pop()
        destroy(tail)


def input(key):
    global direction, next_direction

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
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
