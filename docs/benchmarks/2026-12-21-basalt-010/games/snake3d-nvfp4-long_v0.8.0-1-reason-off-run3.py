from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(parent=floor, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#1a3a1a'))
    Entity(parent=floor, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.from_hex('#1a3a1a'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  color=color.white, scale=2, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  color=color.gray, scale=1.4, font='Consolas')

game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      color=color.red, scale=3, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    color=color.orange, scale=1.8, font='Consolas', enabled=False)

title_text = Text(text='3D SNAKE', position=(0, 0.45), origin='center',
                  color=color.lime, scale=2.5, font='Consolas')

snake_segments = []
food = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def spawn_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if free:
        pos = random.choice(free)
        if food:
            destroy(food)
        food = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=grid_to_world(pos[0], pos[1]),
            color=color.red,
            texture='white_cube'
        )
        food.grid_pos = pos


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        seg = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=grid_to_world(start_x, gz),
            color=color.lime if i == 0 else color.from_hex('#00aa00'),
            texture='white_cube'
        )
        snake_segments.append(seg)


def reset_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food, snake_segments

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food:
        destroy(food)
        food = None

    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    move_interval = SPEED_START

    game_over_text.enabled = False
    restart_text.enabled = False
    title_text.enabled = True

    score_text.text = 'Score: 0'
    speed_text.text = ''

    create_snake()
    for seg in snake_segments:
        snake_body.append((int(round(seg.x / CELL_SIZE + GRID_SIZE / 2 - 0.5)),
                           int(round(seg.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))))

    spawn_food()


def update_snake_body():
    global snake_body
    snake_body = []
    for seg in snake_segments:
        gx = int(round(seg.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gz = int(round(seg.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        snake_body.append((gx, gz))


def move_snake():
    global direction, next_direction, score, game_over, move_interval, food

    direction = next_direction
    update_snake_body()

    head = snake_body[0]
    dx, dz = direction
    new_x = head[0] + dx
    new_z = head[1] + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        trigger_game_over()
        return

    if (new_x, new_z) in snake_body[1:]:
        trigger_game_over()
        return

    new_world = grid_to_world(new_x, new_z)

    ate = False
    if food and (new_x, new_z) == (food.grid_pos[0], food.grid_pos[1]):
        ate = True
        score += 10
        score_text.text = f'Score: {score}'
        global current_speed
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_segments)}'

    new_seg = Entity(
        model='cube',
        scale=(0.85, 0.85, 0.85),
        position=new_world,
        color=color.lime,
        texture='white_cube'
    )

    snake_segments.insert(0, new_seg)

    if not ate:
        old = snake_segments.pop()
        destroy(old)

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.lime
        else:
            t = i / max(len(snake_segments), 1)
            g = int(170 - t * 80)
            seg.color = color.rgb(0, g, 0)

    if ate:
        spawn_food()


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    title_text.enabled = False


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            reset_game()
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


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()

    if food:
        food.rotation_y += time.dt * 90
        food.y = 0.4 + abs(sin(time.time() * 3)) * 0.2


reset_game()
app.run()
