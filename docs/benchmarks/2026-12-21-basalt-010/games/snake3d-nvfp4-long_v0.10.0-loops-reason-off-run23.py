from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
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

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.from_hex('#8B4513')
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_body = []
snake_head = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity
    free = []
    occupied = set(snake_cells)
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        return
    pos = random.choice(free)
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = CELL_SIZE * 0.35


def init_game():
    global snake_body, snake_cells, direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity, snake_head

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    snake_cells = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        wx, wz = grid_to_world(gx, start_y)
        if i == 0:
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=(wx, CELL_SIZE * 0.425, wz),
                color=color.from_hex('#00cc44'),
                shader=lit_with_shadows_shader
            )
            snake_head = seg
        else:
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
                position=(wx, CELL_SIZE * 0.375, wz),
                color=color.from_hex('#009933'),
                shader=lit_with_shadows_shader
            )
        snake_body.append(seg)
        snake_cells.append((gx, start_y))

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def update_snake_colors():
    for i, seg in enumerate(snake_body):
        if i == 0:
            seg.color = color.from_hex('#00cc44')
            seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
            seg.y = CELL_SIZE * 0.425
        else:
            t = i / max(len(snake_body) - 1, 1)
            r = int(0 + t * 0)
            g = int(153 - t * 50)
            b = int(51 - t * 30)
            seg.color = color.rgb(r, g, b)
            seg.scale = (CELL_SIZE * (0.75 - t * 0.15),) * 3
            seg.y = CELL_SIZE * (0.375 - t * 0.05)


def move_snake():
    global direction, next_direction, score, game_over, current_speed, move_timer

    direction = next_direction

    head_x, head_y = snake_cells[0]
    dx, dy = direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    if (new_x, new_y) in snake_cells[1:]:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    ate = (new_x, new_y) == snake_cells[0] or (
        food_entity and abs(food_entity.x - grid_to_world(new_x, new_y)[0]) < 0.1 and
        abs(food_entity.z - grid_to_world(new_x, new_y)[1]) < 0.1
    )

    wx, wz = grid_to_world(new_x, new_y)

    if ate:
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
            position=(snake_body[-1].x, CELL_SIZE * 0.375, snake_body[-1].z),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        snake_body.append(new_seg)
        snake_cells.append((new_x, new_y))

        new_seg.animate_position((wx, CELL_SIZE * 0.375, wz), duration=0.1)

        score += 10
        score_text.text = f'Score: {score}'

        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'

        spawn_food()
    else:
        old_cells = list(snake_cells)
        snake_cells.insert(0, (new_x, new_y))
        snake_cells.pop()

        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
            position=(snake_body[-1].x, CELL_SIZE * 0.375, snake_body[-1].z),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        snake_body.append(new_seg)
        snake_body.pop(0)

    for i, seg in enumerate(snake_body):
        gx, gy = snake_cells[i]
        wx, wz = grid_to_world(gx, gy)
        seg.animate_position((wx, seg.y, wz), duration=current_speed * 0.8)

    update_snake_colors()


def update():
    global move_timer, game_over, next_direction

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.2


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


init_game()
app.run()
