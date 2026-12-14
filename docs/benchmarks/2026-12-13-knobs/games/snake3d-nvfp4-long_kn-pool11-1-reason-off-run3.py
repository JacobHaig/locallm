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

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=1.8, color=color.orange, enabled=False)

snake_segments = []
snake_materials = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                     position=(wx, CELL_SIZE * 0.35, wz),
                     color=color.from_hex('#00cc44'),
                     shader=lit_with_shadows_shader)
        eye_l = Entity(model='sphere', scale=0.15, position=(wx - 0.2, CELL_SIZE * 0.55, wz + 0.25),
                       color=color.white, parent=seg, local_position=(-0.22, 0.28, 0.28))
        eye_r = Entity(model='sphere', scale=0.15, position=(wx + 0.2, CELL_SIZE * 0.55, wz + 0.25),
                       color=color.white, parent=seg, local_position=(0.22, 0.28, 0.28))
        pupil_l = Entity(model='sphere', scale=0.08, position=(0, 0, 0.07),
                         color=color.black, parent=eye_l)
        pupil_r = Entity(model='sphere', scale=0.08, position=(0, 0, 0.07),
                         color=color.black, parent=eye_r)
    else:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                     position=(wx, CELL_SIZE * 0.3, wz),
                     color=color.from_hex('#009933'),
                     shader=lit_with_shadows_shader)
    return seg


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.5, wz),
                         color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_body, direction, next_direction, score
    global game_over, speed, move_timer, food_entity, paused

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0
    paused = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(dt):
    global direction, next_direction, score, game_over, speed, move_timer, paused

    if game_over or paused:
        if food_entity:
            food_entity.rotation_y += 90 * dt
            food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.real_time * 3))
        return

    if food_entity:
        food_entity.rotation_y += 90 * dt
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.real_time * 3))

    move_timer += dt
    if move_timer < 1.0 / speed:
        return
    move_timer = 0.0

    direction = next_direction
    dx, dz = direction
    head_x, head_z = snake_body[0]
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    old_tail = snake_body[-1]
    snake_body.insert(0, (new_x, new_z))

    ate = False
    if food_entity:
        fx, fz = grid_to_world(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5,
                               food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5)
        wx, wz = grid_to_world(new_x, new_z)
        if abs(new_x - (round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))) < 0.5 and \
           abs(new_z - (round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))) < 0.5:
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        spawn_food()
        new_seg = create_snake_segment(new_x, new_z)
        snake_segments.insert(0, new_seg)
    else:
        snake_body.pop()
        if snake_segments:
            old_seg = snake_segments.pop()
            destroy(old_seg)

    new_head = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.insert(0, new_head)

    for i, seg in enumerate(snake_segments):
        gx, gz = snake_body[i]
        wx, wz = grid_to_world(gx, gz)
        if i == 0:
            seg.y = CELL_SIZE * 0.35
        else:
            seg.y = CELL_SIZE * 0.3


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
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
