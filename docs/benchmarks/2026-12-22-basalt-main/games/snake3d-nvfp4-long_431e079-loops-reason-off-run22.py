from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, 30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.02, 0),
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.02, pos),
        color=color.from_hex('#1a3a1a')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

snake_material = lit_with_shadows_shader
snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
paused = False
move_timer = 0
move_delay = MOVE_DELAY_START
move_counter = 0

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin='center', enabled=False)
instructions_text = Text(text='WASD / Arrow Keys to move | R to restart',
                         position=(-0.85, -0.45), scale=1.0,
                         color=color.gray, origin=(-0.5, 0.5))


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


def create_snake_segment(gx, gy, is_head=False):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=color.from_hex('#00cc44') if not is_head else color.from_hex('#00ff55'),
        shader=snake_material
    )
    return seg


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fy),
        color=color.red,
        shader=snake_material
    )
    food_entity.y = 0.35


def init_game():
    global snake_body, snake_segments, direction, next_direction
    global score, game_over, move_delay, move_timer, move_counter, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    snake_body.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    snake_body = [(start_x, start_y), (start_x, start_y - 1), (start_x, start_y - 2)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_delay = MOVE_DELAY_START
    move_timer = 0
    move_counter = 0

    for i, (gx, gy) in enumerate(snake_body):
        seg = create_snake_segment(gx, gy, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#666666')


def update_snake():
    global direction, next_direction, score, move_delay, move_counter

    direction = next_direction
    head_x, head_y = snake_body[0]
    dx, dy = direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))

    ate = False
    if food_entity:
        fx = int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        fy = int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        if (new_x, new_y) == (fx, fy):
            ate = True

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, move_delay - SPEED_INCREMENT)
        spawn_food()
    else:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        seg.x = grid_to_world(gx, gx).x if False else (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        seg.z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        if i == 0:
            seg.color = color.from_hex('#00ff55')
        else:
            t = i / max(len(snake_body) - 1, 1)
            r = int(0 + t * 0)
            g = int(204 - t * 80)
            b = int(68 - t * 30)
            seg.color = color.rgb(r, g, b)

    if len(snake_body) > len(snake_segments):
        gx, gy = snake_body[-1]
        seg = create_snake_segment(gx, gy)
        snake_segments.append(seg)


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_delay:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
