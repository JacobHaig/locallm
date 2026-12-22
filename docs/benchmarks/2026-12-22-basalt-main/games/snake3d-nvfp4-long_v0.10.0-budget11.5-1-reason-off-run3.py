from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionLight()
EditorCamera()

board = Entity(
    model='cube',
    scale=(GRID * CELL, 0.1, GRID * CELL),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID, GRID)
)

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
half = GRID * CELL / 2

walls = [
    Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
           y=wall_h / 2, z=half + wall_t / 2, color=wall_color),
    Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
           y=wall_h / 2, z=-half - wall_t / 2, color=wall_color),
    Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
           y=wall_h / 2, x=half + wall_t / 2, color=wall_color),
    Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
           y=wall_h / 2, x=-half - wall_t / 2, color=wall_color),
]

for i in range(GRID + 1):
    pos = -half + i * CELL
    Entity(model='cube', scale=(GRID * CELL, 0.02, 0.02), y=0.01, z=pos, color=color.rgba(255, 255, 255, 30))
    Entity(model='cube', scale=(0.02, 0.02, GRID * CELL), y=0.01, x=pos, color=color.rgba(255, 255, 255, 30))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      background=True)
restart_text = Text(text='', position=(0, -0.15), scale=2, color=color.yellow, origin=(0, 0))

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
speed = BASE_SPEED
move_timer = 0.0
direction_locked = False


def grid_to_world(gx, gy):
    x = (gx - GRID / 2 + 0.5) * CELL
    z = (gy - GRID / 2 + 0.5) * CELL
    return x, z


def create_snake_segment(gx, gy, is_head=False):
    x, z = grid_to_world(gx, gy)
    if is_head:
        seg = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.7, CELL * 0.9),
                     position=(x, CELL * 0.35, z),
                     color=color.from_hex('#00cc44'))
        eye_l = Entity(model='sphere', scale=CELL * 0.15,
                      position=(x - CELL * 0.2, CELL * 0.55, z + CELL * 0.35),
                      color=color.black, parent=seg)
        eye_r = Entity(model='sphere', scale=CELL * 0.15,
                      position=(x + CELL * 0.2, CELL * 0.55, z + CELL * 0.35),
                      color=color.black, parent=seg)
    else:
        seg = Entity(model='cube', scale=(CELL * 0.85, CELL * 0.6, CELL * 0.85),
                     position=(x, CELL * 0.3, z),
                     color=color.from_hex('#00aa33'))
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_positions)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    fx, fz = grid_to_world(*food_pos)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                         position=(fx, CELL * 0.35, fz),
                         color=color.red, rotation=(0, 45, 0))


snake_positions = []


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global speed, move_timer, direction_locked, food_entity, food_pos, snake_positions

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_positions = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    speed = BASE_SPEED
    move_timer = 0.0
    direction_locked = False

    start_x = GRID // 2
    start_y = GRID // 2

    for i in range(3):
        gy = start_y - i
        snake_positions.append((start_x, gy))
        seg = create_snake_segment(start_x, gy, is_head=(i == 0))
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg.color = color.from_hex('#660000')


def get_opposite(d):
    return (-d[0], -d[1])


def input(key):
    global snake_direction, next_direction, direction_locked, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if direction_locked:
        return

    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = (0, 1)
    elif key in ('down arrow', 's'):
        new_dir = (0, -1)
    elif key in ('left arrow', 'a'):
        new_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        new_dir = (1, 0)

    if new_dir:
        opposite = get_opposite(snake_direction)
        if new_dir != opposite and new_dir != snake_direction:
            next_direction = new_dir


def update(animation_dt):
    global snake_direction, next_direction, score, speed, move_timer
    global direction_locked, game_over, food_entity

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * animation_dt
        food_entity.y = CELL * 0.35 + 0.1 * sin(time.real_time * 3)

    if game_over:
        return

    move_timer += animation_dt
    interval = 1.0 / speed

    if move_timer < interval:
        return

    move_timer -= interval
    direction_locked = False
    snake_direction = next_direction

    head_x, head_y = snake_positions[0]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID or new_y < 0 or new_y >= GRID:
        end_game()
        return

    if (new_x, new_y) in snake_positions[1:]:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_y == food_pos[1])

    snake_positions.insert(0, (new_x, new_y))

    new_seg = create_snake_segment(new_x, new_y, is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.from_hex('#00aa33')

    if not ate:
        snake_positions.pop()
        old_tail = snake_segments.pop()
        destroy(old_tail)
    else:
        score += 10
        score_text.text = f'Score: {score}'
        speed = min(BASE_SPEED + score * SPEED_INCREMENT / 10, MAX_SPEED)
        speed_text.text = f'Speed: {speed / BASE_SPEED:.1f}x'
        spawn_food()

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_positions[i]
        wx, wz = grid_to_world(gx, gy)
        seg.x = wx
        seg.z = wz


init_game()
app.run()
