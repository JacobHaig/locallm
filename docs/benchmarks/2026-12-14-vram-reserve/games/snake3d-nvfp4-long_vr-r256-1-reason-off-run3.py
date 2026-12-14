from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_DECREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity.model = Model
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        parent=grid_lines,
        position=(pos, 0.06, 0),
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#3a7a32')
    )
    Entity(
        model='cube',
        parent=grid_lines,
        position=(0, 0.06, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        color=color.from_hex('#3a7a32')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', position=(pos, wall_height / 2, -half),
           scale=(0.3, wall_height, 0.3), color=wall_color)
    Entity(model='cube', position=(pos, wall_height / 2, half),
           scale=(0.3, wall_height, 0.3), color=wall_color)
    Entity(model='cube', position=(-half, wall_height / 2, pos),
           scale=(0.3, wall_height, 0.3), color=wall_color)
    Entity(model='cube', position=(half, wall_height / 2, pos),
           scale=(0.3, wall_height, 0.3), color=wall_color)

for x, z in [(-half, -half), (-half, half), (half, -half), (half, half)]:
    Entity(model='cube', position=(x, wall_height / 2 + 0.1, z),
           scale=(0.5, wall_height + 0.2, 0.5), color=color.from_hex('#654321'))

for i in range(GRID_SIZE):
    p = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    Entity(model='cube', position=(p, wall_height / 2, -half),
           scale=(CELL_SIZE - 0.3, wall_height, 0.15), color=color.from_hex('#A0522D'))
    Entity(model='cube', position=(p, wall_height / 2, half),
           scale=(CELL_SIZE - 0.3, wall_height, 0.15), color=color.from_hex('#A0522D'))
    Entity(model='cube', position=(-half, wall_height / 2, p),
           scale=(0.15, wall_height, CELL_SIZE - 0.3), color=color.from_hex('#A0522D'))
    Entity(model='cube', position=(half, wall_height / 2, p),
           scale=(0.15, wall_height, CELL_SIZE - 0.3), color=color.from_hex('#A0522D'))

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38),
                  scale=1.0, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1),
                    scale=1.5, color=color.yellow, origin=(0, 0), enabled=False)
title_text = Text(text='3D SNAKE', position=(0, 0.45), scale=2,
                  color=color.lime, origin=(0, 0))

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
game_over = False
score = 0
move_timer = 0
current_speed = BASE_SPEED
grow_pending = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            position=(wx, 0.45, wz),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.from_hex('#00cc44')
        )
        eye_l = Entity(model='sphere', parent=seg, position=(-0.2, 0.2, 0.35),
                       scale=0.2, color=color.white)
        eye_r = Entity(model='sphere', parent=seg, position=(0.2, 0.2, 0.35),
                       scale=0.2, color=color.white)
        pupil_l = Entity(model='sphere', parent=eye_l, position=(0, 0, 0.08),
                         scale=0.5, color=color.black)
        pupil_r = Entity(model='sphere', parent=eye_r, position=(0, 0, 0.08),
                         scale=0.5, color=color.black)
    else:
        seg = Entity(
            model='cube',
            position=(wx, 0.35, wz),
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.7, CELL_SIZE * 0.8),
            color=color.from_hex('#009933')
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_position = random.choice(free)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=(wx, 0.5, wz),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.red
    )
    food_entity.animation_anim = None


def init_game():
    global snake_body, snake_segments, snake_direction, next_direction
    global game_over, score, move_timer, current_speed, grow_pending
    global food_entity, food_position, game_over_text, restart_text, title_text

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    snake_direction = (1, 0)
    next_direction = (1, 0)
    game_over = False
    score = 0
    move_timer = 0
    current_speed = BASE_SPEED
    grow_pending = 0

    for i, (gx, gz) in enumerate(snake_body):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False
    title_text.enabled = True

    spawn_food()


def end_game():
    global game_over, game_over_text, restart_text, title_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    title_text.enabled = False
    for seg in snake_segments:
        seg.color = color.from_hex('#666666')
    if food_entity:
        food_entity.color = color.gray


def update_snake():
    global snake_body, snake_segments, snake_direction, next_direction
    global score, grow_pending, food_position, current_speed

    snake_direction = next_direction
    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    ate = False
    if (new_x, new_z) == food_position:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_DECREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'

    if not ate:
        snake_body.pop()

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    for i, (gx, gz) in enumerate(snake_body):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append(seg)

    if ate:
        spawn_food()

    head_seg = snake_segments[0]
    if dx == 1:
        head_seg.rotation_y = 90
    elif dx == -1:
        head_seg.rotation_y = -90
    elif dz == 1:
        head_seg.rotation_y = 0
    elif dz == -1:
        head_seg.rotation_y = 180


def input(key):
    global next_direction, game_over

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

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


init_game()
app.run()
