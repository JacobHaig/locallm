from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.hex('3a7a33'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.hex('3a7a33'))

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.hex('8b4513')
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
current_speed = SPEED_START
move_timer = 0.0
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.hex('00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=seg, model='sphere', scale=(0.15, 0.15, 0.15),
                       position=(0.2, 0.25, 0.3), color=color.white)
        eye_r = Entity(parent=seg, model='sphere', scale=(0.15, 0.15, 0.15),
                       position=(-0.2, 0.25, 0.3), color=color.white)
        pupil_l = Entity(parent=eye_l, model='sphere', scale=(0.08, 0.08, 0.08),
                         position=(0.03, 0, 0.05), color=color.black)
        pupil_r = Entity(parent=eye_r, model='sphere', scale=(0.08, 0.08, 0.08),
                         position=(-0.03, 0, 0.05), color=color.black)
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.hex('00aa33'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    wx, wz = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.hex('ff3333'),
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global current_speed, move_timer, food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0

    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        seg.x = gx
        seg.z = start_z
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_speed_display():
    speed_text.text = f'Speed: {current_speed:.3f}'


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (1, 0):
            next_direction = (1, 0)


def update(input):
    global snake_direction, next_direction, score, current_speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head = snake_segments[0]
    new_x = head.x + snake_direction[0]
    new_z = head.z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.x == new_x and seg.z == new_z:
            end_game()
            return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        snake_segments[i].x = prev.x
        snake_segments[i].z = prev.z
        wx, wz = grid_to_world(snake_segments[i].x, snake_segments[i].z)
        snake_segments[i].position = (wx, snake_segments[i].y, wz)

    head.x = new_x
    head.z = new_z
    wx, wz = grid_to_world(new_x, new_z)
    head.position = (wx, head.y, wz)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        update_speed_display()

        tail = snake_segments[-1]
        new_seg = create_snake_segment(tail.x, tail.z, is_head=False)
        new_seg.x = tail.x
        new_seg.z = tail.z
        snake_segments.append(new_seg)

        spawn_food()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.time() * 3))


init_game()
update_speed_display()
app.run()
