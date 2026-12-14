from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
    color=color.from_hex('#2d5a27'), texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    Entity(model='cube', scale=(0.03, 0.01, GRID_SIZE),
           position=(i - 0.5, 0.01, GRID_SIZE / 2 - 0.5),
           color=color.from_hex('#1a3a1a'), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.03),
           position=(GRID_SIZE / 2 - 0.5, 0.01, i - 0.5),
           color=color.from_hex('#1a3a1a'), parent=grid_lines)

wall_color = color.from_hex('#8B4513')
wall_height = 1.0
wall_thickness = 0.5
Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(GRID_SIZE / 2 - 0.5, wall_height / 2 - 0.5, -wall_thickness / 2), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(GRID_SIZE / 2 - 0.5, wall_height / 2 - 0.5, GRID_SIZE - 0.5 + wall_thickness / 2), color=wall_color)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
       position=(-wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
       position=(GRID_SIZE - 0.5 + wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE / 2 - 0.5), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.orange,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.05), scale=2, color=color.yellow, origin=(0, 0),
                    font='VeraMono.ttf')

snake_segments = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1
pending_directions = []


def grid_to_world(x, z):
    return Vec3(x, 0.25, z)


def create_snake_segment(x, z, is_head=False):
    col = color.from_hex('#00cc44') if not is_head else color.from_hex('#00ff55')
    e = Entity(model='cube', scale=(0.9, 0.5, 0.9),
               position=grid_to_world(x, z), color=col,
               shader=lit_with_shadows_shader)
    if is_head:
        Entity(model='cube', scale=(0.2, 0.15, 0.2), position=(-0.2, 0.15, 0.3),
               color=color.black, parent=e)
        Entity(model='cube', scale=(0.2, 0.15, 0.2), position=(0.2, 0.15, 0.3),
               color=color.black, parent=e)
    return e


def spawn_food():
    global food_entity
    occupied = set((s.x, s.z) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=grid_to_world(fx, fz),
                         color=color.red, shader=lit_with_shadows_shader)
    food_entity.y = 0.35


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level, food_entity, pending_directions

    for s in snake_segments:
        destroy(s)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)
    pending_directions = []
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = create_snake_segment(start_x - i, start_z, is_head=(i == 0))
        seg.x = start_x - i
        seg.z = start_z
        snake_segments.append(seg)

    snake_segments[0].set_parent(scene)
    spawn_food()
    update_ui()
    game_over_text.text = ''
    restart_text.text = ''


def update_ui():
    global speed_level
    speed_level = int((BASE_SPEED - current_speed) / SPEED_INCREMENT) + 1
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {speed_level}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def get_next_direction():
    if pending_directions:
        return pending_directions.pop(0)
    return next_direction


def step_snake():
    global direction, score, current_speed, food_entity

    new_dir = get_next_direction()
    direction = new_dir

    head = snake_segments[0]
    nx = int(round(head.x)) + direction[0]
    nz = int(round(head.z)) + direction[1]

    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if int(round(seg.x)) == nx and int(round(seg.z)) == nz:
            end_game()
            return

    ate = False
    if food_entity and int(round(food_entity.x)) == nx and int(round(food_entity.z)) == nz:
        ate = True

    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        snake_segments[i].position = Vec3(prev.x, 0.25, prev.z)
        snake_segments[i].x = prev.x
        snake_segments[i].z = prev.z

    head.position = Vec3(nx, 0.25, nz)
    head.x = nx
    head.z = nz

    if ate:
        score += 10
        current_speed = max(MIN_SPEED, BASE_SPEED - (score // 50) * SPEED_INCREMENT)
        tail = snake_segments[-1]
        new_seg = create_snake_segment(int(round(tail.x)), int(round(tail.z)))
        new_seg.x = int(round(tail.x))
        new_seg.z = int(round(tail.z))
        snake_segments.append(new_seg)
        spawn_food()
        update_ui()


def input(key):
    global next_direction, pending_directions

    if game_over:
        if key == 'r':
            init_game()
        return

    dirs = {
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }

    if key in dirs:
        new_dir = dirs[key]
        last_dir = pending_directions[-1] if pending_directions else direction
        if (new_dir[0] + last_dir[0], new_dir[1] + last_dir[1]) != (0, 0):
            if len(pending_directions) < 2:
                pending_directions.append(new_dir)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer -= current_speed
        step_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
