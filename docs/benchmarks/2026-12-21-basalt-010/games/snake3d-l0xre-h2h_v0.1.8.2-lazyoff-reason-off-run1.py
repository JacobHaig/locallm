from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

app = Ursina()

window.color = color.rgb(20, 20, 35)
window.title = '3D Snake'

camera.position = (10, 22, 22)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(position=(5, 20, 5), rotations=(50, 30, 0), shadows=True)
AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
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
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_color = color.rgb(100, 60, 30)
wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), font='Consolas')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), font='Consolas')

snake_segments = []
food_entity = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body = []
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_snake_segment(gx, gz, is_head=False):
    seg_color = color.rgb(0, 200, 50) if is_head else color.rgb(0, 160, 40)
    scale_val = 0.9 if is_head else 0.85
    ent = Entity(
        model='cube',
        scale=(scale_val, scale_val, scale_val),
        position=grid_to_world(gx, gz),
        color=seg_color
    )
    if is_head:
        eye_l = Entity(model='cube', scale=(0.15, 0.15, 0.15), position=(-0.2, 0.15, 0.4), color=color.black, parent=ent)
        eye_r = Entity(model='cube', scale=(0.15, 0.15, 0.15), position=(0.2, 0.15, 0.4), color=color.black, parent=ent)
    return ent


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=0.7,
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 30, 30)
    )
    food_entity.food_pos = pos


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, snake_body, occupied, food_entity

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    occupied = set()
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        head = (i == 0)
        seg = create_snake_segment(gx, start_z, head)
        snake_segments.append(seg)
        snake_body.append((gx, start_z))
        occupied.add((gx, start_z))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg.color = color.rgb(150, 50, 50)


def update_rotation():
    if not snake_segments:
        return
    head = snake_segments[0]
    if direction.x == 1:
        head.rotation_y = 90
    elif direction.x == -1:
        head.rotation_y = -90
    elif direction.z == 1:
        head.rotation_y = 180
    elif direction.z == -1:
        head.rotation_y = 0


def step():
    global direction, next_direction, score, current_speed, food_entity

    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + int(direction.x)
    new_z = head_z + int(direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'

    old_tail = snake_body[-1]
    if not ate:
        tail_seg = snake_segments.pop()
        snake_body.pop()
        occupied.discard(old_tail)
        destroy(tail_seg)

    new_seg = create_snake_segment(new_x, new_z, is_head=False)
    snake_segments.insert(0, new_seg)
    snake_body.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.rgb(0, 160, 40)
        for child in list(old_head.children):
            destroy(child)

    new_head = snake_segments[0]
    new_head.color = color.rgb(0, 220, 60)
    eye_l = Entity(model='cube', scale=(0.15, 0.15, 0.15), position=(-0.2, 0.15, 0.4), color=color.black, parent=new_head)
    eye_r = Entity(model='cube', scale=(0.15, 0.15, 0.15), position=(0.2, 0.15, 0.4), color=color.black, parent=new_head)

    update_rotation()

    if ate:
        spawn_food()


def update(input):
    global move_timer, direction, next_direction, game_over

    if game_over:
        if input.key == 'r':
            init_game()
        return

    if input.key in ('up', 'w') and direction.z != 1:
        next_direction = Vec3(0, 0, -1)
    elif input.key in ('down', 's') and direction.z != -1:
        next_direction = Vec3(0, 0, 1)
    elif input.key in ('left', 'a') and direction.x != 1:
        next_direction = Vec3(-1, 0, 0)
    elif input.key in ('right', 'd') and direction.x != -1:
        next_direction = Vec3(1, 0, 0)

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        step()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


init_game()
app.run()
