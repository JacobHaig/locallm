from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(180, 30, 50),
    shader=lit_with_shadows_shader
)

grid_line_color = color.color(180, 20, 65)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(80, 80, 100)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0),
                      scale=3, color=color.red, enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), origin=(1, 0.5),
                  scale=1.5, color=color.azure)

snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def create_snake_segment(gx, gz, is_head=False):
    c = color.lime if is_head else color.green
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, snake_entities, direction, next_direction
    global score, game_over, current_speed, move_timer, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_entities = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        occupied.add((gx, start_z))
        e = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    speed_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_snake():
    global direction, next_direction, score, current_speed

    direction = next_direction
    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True

    snake_body.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        old = snake_body.pop()
        occupied.discard(old)

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, (gx, gz) in enumerate(snake_body):
        is_head = (i == 0)
        c = color.lime if is_head else color.lerp(color.green, color.dark_green, i / max(len(snake_body), 1))
        e = create_snake_segment(gx, gz, is_head)
        snake_entities.append(e)


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
