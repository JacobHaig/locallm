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

camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(180, 180, 200, 255), intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID * CELL + 1, 0.1, GRID * CELL + 1),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    texture_scale=(GRID, GRID),
    texture='white_cube'
)

wall_color = color.rgb(60, 60, 60)
wall_h = 0.6
wall_t = 0.3
half = GRID * CELL / 2

walls = [
    Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
           origin_y=-0.5, position=(0, 0, -half - wall_t / 2), color=wall_color),
    Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
           origin_y=-0.5, position=(0, 0, half + wall_t / 2), color=wall_color),
    Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
           origin_y=-0.5, position=(-half - wall_t / 2, 0, 0), color=wall_color),
    Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
           origin_y=-0.5, position=(half + wall_t / 2, 0, 0), color=wall_color),
]

grid_lines = []
for i in range(GRID + 1):
    pos = -half + i * CELL
    grid_lines.append(Entity(model='cube', scale=(0.02, 0.01, GRID * CELL),
                             position=(pos, 0.01, 0), color=color.rgb(50, 100, 50)))
    grid_lines.append(Entity(model='cube', scale=(GRID * CELL, 0.01, 0.02),
                             position=(0, 0.01, pos), color=color.rgb(50, 100, 50)))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.8, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_body = []
snake_head = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gy):
    wx = (gx - GRID / 2 + 0.5) * CELL
    wz = (gy - GRID / 2 + 0.5) * CELL
    return wx, wz


def spawn_food():
    global food_entity
    free = []
    occupied = set(snake_cells)
    for x in range(GRID):
        for y in range(GRID):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
        position=(wx, CELL * 0.35, wz),
        color=color.rgb(220, 40, 40),
    )
    food_entity.rotation_y = 45


def add_snake_segment(gx, gy, is_head=False):
    global snake_head
    wx, wz = grid_to_world(gx, gy)
    if is_head:
        e = Entity(
            model='cube',
            scale=(CELL * 0.85, CELL * 0.85, CELL * 0.85),
            position=(wx, CELL * 0.425, wz),
            color=color.rgb(0, 200, 80),
        )
        snake_head = e
        snake_body.insert(0, e)
    else:
        shade = max(0, 180 - len(snake_body) * 3)
        e = Entity(
            model='cube',
            scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
            position=(wx, CELL * 0.4, wz),
            color=color.rgb(0, shade + 40, shade),
        )
        snake_body.insert(0, e)


def init_game():
    global snake_body, snake_cells, direction, next_direction, score
    global game_over, move_timer, current_speed, move_interval, food_entity
    global snake_head

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_cells = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = SPEED_START
    move_interval = SPEED_START
    snake_head = None

    start_x = GRID // 2
    start_y = GRID // 2
    for i in range(3):
        gx = start_x - i
        snake_cells.append((gx, start_y))
        add_snake_segment(gx, start_y, is_head=(i == 0))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(dt):
    global direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += dt
    if move_timer < move_interval:
        return

    move_timer = 0.0

    direction = next_direction

    head = snake_cells[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID or
            new_head[1] < 0 or new_head[1] >= GRID):
        end_game()
        return

    if new_head in snake_cells:
        end_game()
        return

    ate = False
    if food_entity:
        fwx, fwz = grid_to_world(food_entity.x, food_entity.z)
        nwx, nwz = grid_to_world(new_head[0], new_head[1])
        if abs(nwx - fwx) < 0.1 and abs(nwz - fwz) < 0.1:
            ate = True

    tail = snake_body[-1]
    snake_body.pop()
    snake_cells.pop()
    destroy(tail)

    add_snake_segment(new_head[0], new_head[1], is_head=True)
    snake_cells.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_STEP)
        move_interval = current_speed
        spawn_food()

    if food_entity:
        food_entity.rotation_y += 90 * dt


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


init_game()
app.run()
