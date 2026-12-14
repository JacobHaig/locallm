from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.08
SPEED_STEP = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane', scale=(GRID * CELL, 1, GRID * CELL),
    position=(0, -0.5, 0), color=color.from_hex('#2d5a27'),
    texture='white_cube', texture_scale=(GRID, GRID)
)

grid_lines = Entity(parent=floor)
for i in range(GRID + 1):
    pos = -GRID * CELL / 2 + i * CELL
    Entity(model='plane', scale=(GRID * CELL, 1, 0.02), position=(0, 0.01, pos),
           color=color.from_hex('#3a7a32'), parent=grid_lines)
    Entity(model='plane', scale=(0.02, 1, GRID * CELL), position=(pos, 0.01, 0),
           color=color.from_hex('#3a7a32'), parent=grid_lines)

wall_color = color.from_hex('#8B4513')
wall_h = 0.8
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.4), position=(0, wall_h / 2 - 0.5, half + 0.2), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.4), position=(0, wall_h / 2 - 0.5, -half - 0.2), color=wall_color)
Entity(model='cube', scale=(0.4, wall_h, GRID * CELL + 0.4), position=(half + 0.2, wall_h / 2 - 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.4, wall_h, GRID * CELL + 0.4), position=(-half - 0.2, wall_h / 2 - 0.5, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Data16', origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray,
                  font='Data16', origin=(-0.5, 0.5))

game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      origin=(0, 0), font='Data16')
restart_text = Text(text='', position=(0, 0.4), scale=2, color=color.yellow,
                    origin=(0, 0), font='Data16')

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
pending_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    wx = (gx - GRID / 2 + 0.5) * CELL
    wz = (gz - GRID / 2 + 0.5) * CELL
    return (wx, 0, wz)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
        position=grid_to_world(fx, fz),
        color=color.red, texture='white_cube'
    )
    food_entity.food_pos = (fx, fz)


def add_segment(gx, gz):
    seg = Entity(
        model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
        position=grid_to_world(gx, gz),
        color=color.from_hex('#00cc44'), texture='white_cube'
    )
    snake_segments.append(seg)


def init_game():
    global snake_segments, food_entity, snake_body, direction, pending_direction
    global score, game_over, move_timer, current_speed, move_interval

    for s in snake_segments:
        destroy(s)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    pending_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    move_interval = SPEED_START

    start_x = GRID // 2
    start_z = GRID // 2
    for i in range(3):
        gz = start_z - i
        snake_body.append((start_x, gz))
        add_segment(start_x, gz)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for s in snake_segments:
        s.color = color.from_hex('#666666')
    if food_entity:
        food_entity.color = color.from_hex('#663333')


def opposite(d):
    return (-d[0], -d[1])


def input(key):
    global direction, pending_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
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
        opp = opposite(direction)
        if new_dir != opp and (new_dir[0] + direction[0], new_dir[1] + direction[1]) != (0, 0):
            pending_direction = new_dir


def update():
    global direction, pending_direction, score, move_timer, current_speed, move_interval, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = pending_direction

    head_x, head_z = snake_body[-1]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID or new_z < 0 or new_z >= GRID:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))
    add_segment(new_x, new_z)

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        ate = True
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_STEP)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()

    if not ate:
        removed = snake_body.pop(0)
        if snake_segments:
            old = snake_segments.pop(0)
            destroy(old)

    for i, seg in enumerate(snake_segments):
        target = grid_to_world(*snake_body[i])
        seg.position = target

    if food_entity:
        food_entity.y = 0.1 + abs(sin(time.time * 3)) * 0.2
        food_entity.rotation_y += time.dt * 90

    head_color_val = max(0, min(255, int(200 - len(snake_body) * 2)))
    if snake_segments:
        snake_segments[-1].color = color.from_hex('#00ff66')
        for i, seg in enumerate(snake_segments[:-1]):
            brightness = 0.4 + 0.6 * (i / max(len(snake_segments) - 1, 1))
            g = int(100 + 100 * brightness)
            seg.color = color.rgb(0, g, int(40 * brightness))


init_game()
app.run()
