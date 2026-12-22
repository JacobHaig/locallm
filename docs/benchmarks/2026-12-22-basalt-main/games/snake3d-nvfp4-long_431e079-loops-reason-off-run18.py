from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

board_objects = []
snake_objects = []
food_obj = None

camera.position = (0, 22, 18)
camera.rotation = (50, 0, 0)
camera.fov = 50

Direction3D = Vec3
Direction2D = Vec2

direction = Direction3D.up
pending_direction = direction
move_timer = 0.0
move_delay = MOVE_DELAY_START
game_over = False
score = 0
snake_cells = []
food_cell = None

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.from_hex('#3a7a32')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=grid_line_color,
        unlit=True
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
        position=(0, 0.01, pos),
        color=grid_line_color,
        unlit=True
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0),
    anchor='center',
    scale=3,
    color=color.red,
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    anchor='center',
    scale=2,
    color=color.yellow,
    background=True
)

direction_text = Text(
    text='',
    position=(0.85, 0.45),
    anchor='right',
    scale=1.5,
    color=color.orange,
    background=True
)


def cell_to_world(cx, cy):
    x = (cx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (cy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.35, z)


def create_snake_segment(cx, cy, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=cell_to_world(cx, cy),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader,
            collider='box'
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.6, CELL_SIZE * 0.75),
            position=cell_to_world(cx, cy),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader,
            collider='box'
        )
    return seg


def create_food(cx, cy):
    f = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
        position=cell_to_world(cx, cy),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    f.y = 0.4
    return f


def spawn_food():
    global food_obj, food_cell
    occupied = set(snake_cells)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food_obj:
        destroy(food_obj)
    food_obj = create_food(food_cell[0], food_cell[1])


def init_game():
    global snake_cells, direction, pending_direction, move_delay, game_over, score
    global food_obj, food_cell, move_timer

    for obj in snake_objects:
        destroy(obj)
    snake_objects.clear()
    if food_obj:
        destroy(food_obj)
        food_obj = None

    snake_cells = []
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        cx = start_x - i
        snake_cells.append((cx, start_y))

    for i, (cx, cy) in enumerate(snake_cells):
        seg = create_snake_segment(cx, cy, is_head=(i == 0))
        snake_objects.append(seg)

    direction = Direction3D.up
    pending_direction = direction
    move_delay = MOVE_DELAY_START
    game_over = False
    score = 0
    move_timer = 0.0

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''
    direction_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def is_opposite(d1, d2):
    return (d1 + d2).length() < 0.01


def update_direction(new_dir):
    global pending_direction
    if not is_opposite(new_dir, direction):
        pending_direction = new_dir


def input(key):
    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        update_direction(Direction3D.up)
    elif key in ('down arrow', 's'):
        update_direction(Direction3D.down)
    elif key in ('left arrow', 'a'):
        update_direction(Direction3D.left)
    elif key in ('right arrow', 'd'):
        update_direction(Direction3D.right)


def animate_food():
    if food_obj and not game_over:
        food_obj.rotation_y += time.dt * 90
        food_obj.y = 0.4 + 0.1 * abs(sin(time.time * 3))


def update(move_timer=None):
    global move_timer, direction, pending_direction, game_over, score, move_delay

    animate_food()

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_delay:
        return

    move_timer = 0.0

    direction = pending_direction

    head_cx, head_cy = snake_cells[0]
    new_cx = head_cx + int(direction.x)
    new_cy = head_cy + int(direction.z)

    if new_cx < 0 or new_cx >= GRID_SIZE or new_cy < 0 or new_cy >= GRID_SIZE:
        end_game()
        return

    if (new_cx, new_cy) in snake_cells:
        end_game()
        return

    snake_cells.insert(0, (new_cx, new_cy))

    ate = (new_cx == food_cell[0] and new_cy == food_cell[1])

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - score * SPEED_INCREMENT)
        spawn_food()
        new_seg = create_snake_segment(snake_cells[-1][0], snake_cells[-1][1], is_head=False)
        snake_objects.append(new_seg)
    else:
        removed = snake_objects.pop()
        destroy(removed)

    for i, seg in enumerate(snake_objects):
        cx, cy = snake_cells[i]
        target = cell_to_world(cx, cy)
        seg.x = target.x
        seg.z = target.z
        if i == 0:
            seg.color = color.from_hex('#00cc44')
            seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85)
        else:
            t = i / max(len(snake_objects) - 1, 1)
            r = int(0 + t * 0)
            g = int(153 - t * 60)
            b = int(51 - t * 30)
            seg.color = color.rgb(r, max(g, 40), max(b, 10))
            seg.scale = (CELL_SIZE * (0.75 - t * 0.15), CELL_SIZE * (0.6 - t * 0.1),
                         CELL_SIZE * (0.75 - t * 0.15))

    dir_names = []
    if direction.x > 0:
        dir_names.append('RIGHT')
    elif direction.x < 0:
        dir_names.append('LEFT')
    if direction.z > 0:
        dir_names.append('UP')
    elif direction.z < 0:
        dir_names.append('DOWN')
    direction_text.text = 'Dir: ' + '/'.join(dir_names)


init_game()
app.run()
