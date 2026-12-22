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
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(160, 30, 100),
    shader=lit_with_shadows_shader,
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.color(120, 10, 80))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.color(120, 10, 80))

wall_color = color.rgb(80, 80, 100)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
for wx, wz, sx, sz in [
    (0, half + 0.15, GRID_SIZE * CELL_SIZE + 0.6, 0.3),
    (0, -half - 0.15, GRID_SIZE * CELL_SIZE + 0.6, 0.3),
    (half + 0.15, 0, 0.3, GRID_SIZE * CELL_SIZE + 0.6),
    (-half - 0.15, 0, 0.3, GRID_SIZE * CELL_SIZE + 0.6),
]:
    Entity(model='cube', scale=(sx, wall_h, sz), position=(wx, wall_h / 2, wz),
           color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=2.5, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.gray,
                  origin=(-0.5, 0.5))

snake_segments = []
snake_entities = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
move_delay = MOVE_DELAY_START
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake():
    global snake_segments, snake_entities, snake_body, direction, next_direction
    global score, game_over, move_delay, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    snake_segments = []
    snake_entities = []
    snake_body = []
    occupied = set()
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_delay = MOVE_DELAY_START
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        snake_body.append((start_x, gz))
        occupied.add((start_x, gz))
        wx, wz = grid_to_world(start_x, gz)
        shade = 1.0 - i * 0.15
        c = color.lerp(color.rgb(30, 180, 30), color.rgb(20, 100, 20), i / 3)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                   position=(wx, CELL_SIZE * 0.35, wz), color=c,
                   shader=lit_with_shadows_shader)
        snake_entities.append(e)

    head = snake_entities[0]
    head.color = color.rgb(50, 220, 50)
    head.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.8, CELL_SIZE * 0.95)

    score_text.text = f'Score: {score}'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None

    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return

    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.35, wz), color=color.rgb(220, 50, 50),
                         shader=lit_with_shadows_shader)
    food_entity.food_pos = (fx, fz)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update(dt):
    global move_timer, direction, next_direction, score, game_over, move_delay

    if game_over:
        return

    move_timer += dt

    if food_entity:
        food_entity.rotation_y += 90 * dt
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))

    if move_timer >= move_delay:
        move_timer = 0.0
        direction = next_direction

        head_x, head_z = snake_body[0]
        dx, dz = direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            end_game()
            return

        if (new_x, new_z) in occupied:
            end_game()
            return

        snake_body.insert(0, (new_x, new_z))
        occupied.add((new_x, new_z))

        ate = False
        if food_entity and (new_x, new_z) == food_entity.food_pos:
            ate = True
            score += 1
            score_text.text = f'Score: {score}'
            move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {move_delay:.3f}s'
            spawn_food()

        if not ate:
            old = snake_body.pop()
            occupied.discard(old)

        while len(snake_entities) < len(snake_body):
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.65, CELL_SIZE * 0.85),
                       color=color.lerp(color.rgb(30, 180, 30), color.rgb(20, 100, 20), 0.5),
                       shader=lit_with_shadows_shader)
            snake_entities.append(e)

        for i, (gx, gz) in enumerate(snake_body):
            wx, wz = grid_to_world(gx, gz)
            e = snake_entities[i]
            e.x = wx
            e.z = wz
            if i == 0:
                e.color = color.rgb(50, 220, 50)
                e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.8, CELL_SIZE * 0.95)
            else:
                t = min(i / max(len(snake_body) - 1, 1), 1.0)
                e.color = color.lerp(color.rgb(30, 180, 30), color.rgb(15, 80, 15), t)
                e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.65, CELL_SIZE * 0.85)


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        create_snake()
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


create_snake()
app.run()
