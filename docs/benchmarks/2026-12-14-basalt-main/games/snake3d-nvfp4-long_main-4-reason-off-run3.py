from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    Entity(
        model='cube',
        position=(i * CELL_SIZE - CELL_SIZE / 2, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, i * CELL_SIZE - CELL_SIZE / 2),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 1.0
wall_thickness = 0.5
board_center_x = GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2
board_center_z = GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2
board_width = GRID_SIZE * CELL_SIZE

walls = []
walls.append(Entity(model='cube', position=(board_center_x, wall_height / 2 - 0.5, -CELL_SIZE / 2 - wall_thickness / 2),
                     scale=(board_width + wall_thickness * 2, wall_height, wall_thickness), color=wall_color, collider='box'))
walls.append(Entity(model='cube', position=(board_center_x, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2),
                     scale=(board_width + wall_thickness * 2, wall_height, wall_thickness), color=wall_color, collider='box'))
walls.append(Entity(model='cube', position=(-CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2 - 0.5, board_center_z),
                     scale=(wall_thickness, wall_height, board_width), color=wall_color, collider='box'))
walls.append(Entity(model='cube', position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2 - 0.5, board_center_z),
                     scale=(wall_thickness, wall_height, board_width), color=wall_color, collider='box'))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3, color=color.red)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5), scale=1.5, color=color.yellow)

snake_body = []
snake_head = None
food_entity = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
paused = False


def grid_to_world(gx, gz):
    return Vec3(gx * CELL_SIZE, 0, gz * CELL_SIZE)


def create_snake():
    global snake_body, snake_head, direction, next_direction, score, game_over, current_speed
    global game_over_text, move_timer

    for e in snake_body:
        destroy(e)
    snake_body.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_z)
        if i == 0:
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=pos, color=color.rgb(0, 200, 0), shader=lit_with_shadows_shader)
            snake_head = e
        else:
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                       position=pos, color=color.rgb(0, 160, 0), shader=lit_with_shadows_shader)
        snake_body.append(e)

    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''
    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set()
    for e in snake_body:
        gx = round(e.x / CELL_SIZE)
        gz = round(e.z / CELL_SIZE)
        occupied.add((gx, gz))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    pos = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(pos.x, 0.35, pos.z), color=color.rgb(220, 30, 30),
                         shader=lit_with_shadows_shader)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def grow_snake():
    last = snake_body[-1]
    gx = round(last.x / CELL_SIZE)
    gz = round(last.z / CELL_SIZE)
    pos = grid_to_world(gx, gz)
    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                     position=pos, color=color.rgb(0, 160, 0), shader=lit_with_shadows_shader)
    snake_body.append(new_seg)


def move_snake():
    global direction, next_direction, score, current_speed

    direction = next_direction

    head = snake_body[0]
    new_x = head.x + direction.x * CELL_SIZE
    new_z = head.z + direction.z * CELL_SIZE

    new_gx = round(new_x / CELL_SIZE)
    new_gz = round(new_z / CELL_SIZE)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for i, e in enumerate(snake_body):
        if i < len(snake_body) - 1:
            egx = round(e.x / CELL_SIZE)
            egz = round(e.z / CELL_SIZE)
            if egx == new_gx and egz == new_gz:
                end_game()
                return

    for i in range(len(snake_body) - 1, 0, -1):
        prev = snake_body[i - 1]
        snake_body[i].position = Vec3(prev.x, prev.y, prev.z)

    head.position = Vec3(new_x, head.y, new_z)

    if food_entity:
        dist = abs(head.x - food_entity.x) + abs(head.z - food_entity.z)
        if dist < CELL_SIZE * 0.5:
            score += 10
            score_text.text = f'Score: {score}'
            current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
            speed_text.text = f'Speed: {1.0/current_speed:.1f}'
            grow_snake()
            spawn_food()


def input(key):
    global direction, next_direction, game_over, paused

    if key == 'r':
        create_snake()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


create_snake()
app.run()
