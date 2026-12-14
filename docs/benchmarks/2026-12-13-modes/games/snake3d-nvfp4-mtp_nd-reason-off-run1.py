from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
EditorCamera(active=False)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(80, 50, 40),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    grid_lines.append(Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos), color=color.color(0, 0, 70)
    ))
    grid_lines.append(Entity(
        model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.color(0, 0, 70)
    ))

wall_color = color.rgb(100, 100, 120)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.orange, origin='center', enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=(wx, 0.4, wz),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    c = color.rgb(0, 200, 50) if is_head else color.rgb(30, 160, 40)
    s = 0.85 if is_head else 0.75
    h = 0.45 if is_head else 0.4
    seg = Entity(
        model='cube', scale=(s, h, s),
        position=(wx, h / 2, wz),
        color=c, shader=lit_with_shadows_shader
    )
    snake_segments.append(seg)
    return seg


def init_game():
    global snake_body, direction, next_direction, score, game_over
    global move_interval, current_speed, food_entity, move_timer

    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    move_timer = 0

    for i, (gx, gz) in enumerate(snake_body):
        create_snake_segment(gx, gz, is_head=(i == 0))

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
    global direction, next_direction, score, move_timer, move_interval
    global current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))
    create_snake_segment(new_x, new_z, is_head=True)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.rgb(30, 160, 40)
        old_head.scale = (0.75, 0.4, 0.75)

    fx, fz = grid_to_world(*get_food_grid())
    if food_entity:
        if abs(new_x - get_food_grid()[0]) < 0.5 and abs(new_z - get_food_grid()[1]) < 0.5:
            score += 1
            score_text.text = f'Score: {score}'
            spawn_food()
            current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
            move_interval = current_speed
        else:
            snake_body.pop()
            old_tail = snake_segments.pop()
            destroy(old_tail)


def get_food_grid():
    if food_entity is None:
        return (0, 0)
    wx = food_entity.x
    wz = food_entity.z
    gx = int((wx + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
    gz = int((wz + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
    return (gx, gz)


init_game()
app.run()
