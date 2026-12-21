from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

EditorCamera(active=False)

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

wall_color = color.from_hex('#5c3a1e')
wall_h = 0.6
wall_t = 0.3
for x in range(GRID_SIZE):
    wx = x - HALF + 0.5
    Entity(model='cube', scale=(1, wall_h, wall_t), position=(wx, wall_h / 2, -HALF), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(1, wall_h, wall_t), position=(wx, wall_h / 2, HALF - 1), color=wall_color, shader=lit_with_shadows_shader)
for z in range(GRID_SIZE):
    wz = z - HALF + 0.5
    Entity(model='cube', scale=(wall_t, wall_h, 1), position=(-HALF, wall_h / 2, wz), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(wall_t, wall_h, 1), position=(HALF - 1, wall_h / 2, wz), color=wall_color, shader=lit_with_shadows_shader)

grid_line_color = color.rgba(255, 255, 255, 30)
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE), position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02), position=(0, 0.01, pos - HALF + HALF), color=grid_line_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
paused = False
move_timer = 0.0
base_speed = 0.22
current_speed = base_speed
min_speed = 0.07
speed_increment = 0.004

snake_head_material = color.from_hex('#00cc44')
snake_body_material = color.from_hex('#009933')
snake_tail_material = color.from_hex('#007722')


def grid_to_world(gx, gz):
    return (gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def create_snake_segment(gx, gz, is_head=False):
    wx, wy, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(0.9, 0.9, 0.9),
            position=(wx, wy, wz),
            color=snake_head_material,
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=seg, model='sphere', scale=(0.18, 0.18, 0.18), position=(-0.22, 0.2, 0.35), color=color.white)
        eye_r = Entity(parent=seg, model='sphere', scale=(0.18, 0.18, 0.18), position=(0.22, 0.2, 0.35), color=color.white)
        pupil_l = Entity(parent=eye_l, model='sphere', scale=(0.1, 0.1, 0.1), position=(0.04, 0, 0.04), color=color.black)
        pupil_r = Entity(parent=eye_r, model='sphere', scale=(0.1, 0.1, 0.1), position=(0.04, 0, 0.04), color=color.black)
    else:
        seg = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=(wx, wy, wz),
            color=snake_body_material,
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=(wx, 0.6, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.55


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = base_speed

    start_x = GRID_SIZE // 4
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))

    for i, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\n\nPress R to restart'
    game_over_text.enabled = True


def update_snake():
    global snake_direction, next_direction, score, current_speed, food_pos

    snake_direction = next_direction

    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    snake_segments.insert(0, (new_x, new_z))

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(min_speed, current_speed - speed_increment)
        speed_text.text = f'Speed: {current_speed:.3f}'
        spawn_food()
    else:
        snake_segments.pop()

    for seg in snake_segments:
        destroy(seg)
    snake_segments_copy = list(snake_segments)
    snake_segments = []
    for i, (gx, gz) in enumerate(snake_segments_copy):
        create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append((gx, gz))


def update(input):
    global move_timer, next_direction, game_over

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        update_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.55 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
