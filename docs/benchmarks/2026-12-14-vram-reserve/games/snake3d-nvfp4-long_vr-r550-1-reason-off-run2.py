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
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           x=pos, y=0.01, color=color.from_hex('#1a3a1a'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           z=pos, y=0.01, color=color.from_hex('#1a3a1a'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           y=wall_height / 2, z=half + 0.15, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           y=wall_height / 2, z=-half - 0.15, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           y=wall_height / 2, x=half + 0.15, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           y=wall_height / 2, x=-half - 0.15, color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.orange,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.15), scale=1.8, color=color.yellow, origin=(0, 0),
                    font='VeraMono.ttf')

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def create_snake_segment(gx, gz, is_head=False):
    x, z = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                     position=(x, CELL_SIZE * 0.35, z),
                     color=color.from_hex('#00cc44'), shader=lit_with_shadows_shader)
        eye_l = Entity(parent=seg, model='sphere', scale=(0.15, 0.15, 0.15),
                       position=(-0.2, 0.25, 0.3), color=color.black)
        eye_r = Entity(parent=seg, model='sphere', scale=(0.15, 0.15, 0.15),
                       position=(0.2, 0.25, 0.3), color=color.black)
    else:
        shade = max(0.3, 1.0 - len(snake_segments) * 0.02)
        c = color.from_hex('#00cc44')
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                     position=(x, CELL_SIZE * 0.3, z),
                     color=color.lerp(color.black, c, shade), shader=lit_with_shadows_shader)
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    fx, fz = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(fx, CELL_SIZE * 0.5, fz),
                         color=color.red, shader=lit_with_shadows_shader)


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level, food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1

    for i in range(3):
        gx = start_x
        gz = start_z - i
        snake_segments.append((gx, gz))
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        seg.z = grid_to_world(gx, gz)[1]

    for i, seg in enumerate(snake_segments):
        if i == 0:
            continue

    snake_segments = []
    for i in range(3):
        gx = start_x
        gz = start_z - i
        snake_segments.append((gx, gz))

    for seg in list(scene().children):
        if seg.name.startswith('snake_seg'):
            destroy(seg)

    for i in range(3):
        gx = start_x
        gz = start_z - i
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        seg.name = f'snake_seg_{i}'

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_snake():
    global snake_segments, snake_direction, next_direction, score
    global food_pos, current_speed, speed_level

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments[1:]:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if not ate:
        old_seg = snake_segments.pop()
        ox, oz = grid_to_world(old_seg[0], old_seg[1])
        for child in scene().children:
            if child.name == f'snake_seg_tail':
                destroy(child)
                break
    else:
        score += 10
        score_text.text = f'Score: {score}'
        speed_level = score // 50 + 1
        current_speed = max(MIN_SPEED, BASE_SPEED - speed_level * SPEED_INCREMENT)
        speed_text.text = f'Speed: {speed_level}'
        spawn_food()

    snake_segments.insert(0, (new_x, new_z))

    for child in scene().children:
        if child.name.startswith('snake_head'):
            destroy(child)
            break

    hx, hz = grid_to_world(new_x, new_z)
    head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                  position=(hx, CELL_SIZE * 0.35, hz),
                  color=color.from_hex('#00cc44'), shader=lit_with_shadows_shader)
    head.name = 'snake_head'
    Entity(parent=head, model='sphere', scale=(0.15, 0.15, 0.15),
           position=(-0.2, 0.25, 0.3), color=color.black)
    Entity(parent=head, model='sphere', scale=(0.15, 0.15, 0.15),
           position=(0.2, 0.25, 0.3), color=color.black)

    for i in range(1, len(snake_segments)):
        sx, sz = grid_to_world(snake_segments[i][0], snake_segments[i][1])
        for child in scene().children:
            if child.name == f'snake_seg_{i}':
                child.position = (sx, CELL_SIZE * 0.3, sz)
                break
        else:
            shade = max(0.3, 1.0 - i * 0.02)
            c = color.from_hex('#00cc44')
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                         position=(sx, CELL_SIZE * 0.3, sz),
                         color=color.lerp(color.black, c, shade), shader=lit_with_shadows_shader)
            seg.name = f'snake_seg_{i}'

    if food_entity and not game_over:
        food_entity.y = CELL_SIZE * 0.5 + abs(sin(time.real_time * 3)) * 0.2
        food_entity.rotation_y += time.dt * 90


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            for child in list(scene().children):
                if child.name.startswith('snake_head') or child.name.startswith('snake_seg'):
                    destroy(child)
            init_game()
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
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        update_snake()


init_game()
app.run()
