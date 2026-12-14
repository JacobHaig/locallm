from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader,
    double_sided=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.hex('8B4513')
grid_center_x = GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2
grid_center_z = GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(grid_center_x, wall_height / 2 - 0.5, -CELL_SIZE / 2 - wall_thickness / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(grid_center_x, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2 - 0.5, grid_center_z),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2 - 0.5, grid_center_z),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
]

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            Entity(model='plane', scale=(CELL_SIZE * 0.95, 1, CELL_SIZE * 0.95),
                   position=(i * CELL_SIZE, -0.49, j * CELL_SIZE),
                   color=color.hex('3a7a32'), double_sided=True)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas')
restart_text = Text(text='', position=(0, 0.4), scale=2, color=color.white, origin=(0, 0),
                    font='Consolas')

snake_segments = []
food_entity = None
snake_direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
move_interval = 1.0 / current_speed


def grid_to_world(gx, gz):
    return Vec3(gx * CELL_SIZE, 0.25, gz * CELL_SIZE)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=grid_to_world(start_x, start_z - i),
            color=color.hex('00cc44'),
            shader=lit_with_shadows_shader,
            collider='box'
        )
        snake_segments.append(seg)
    snake_direction = (0, 1)
    next_direction = (0, 1)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    occupied = set()
    for seg in snake_segments:
        gx = round(seg.position.x / CELL_SIZE)
        gz = round(seg.position.z / CELL_SIZE)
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
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz),
        color=color.hex('ff3333'),
        shader=lit_with_shadows_shader,
        y=0.5
    )
    food_entity.y = 0.35


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg.color = color.hex('880000')


def restart_game():
    global score, game_over, current_speed, move_interval, game_over_text, restart_text
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed
    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    create_snake()
    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return
    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global snake_direction, next_direction, score, game_over, current_speed, move_interval, move_timer

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + sin(time.time() * 3) * 0.1

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0.0

    snake_direction = next_direction
    dx, dz = snake_direction

    head = snake_segments[-1]
    new_gx = round(head.position.x / CELL_SIZE) + dx
    new_gz = round(head.position.z / CELL_SIZE) + dz

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments[:-1]:
        seg_gx = round(seg.position.x / CELL_SIZE)
        seg_gz = round(seg.position.z / CELL_SIZE)
        if seg_gx == new_gx and seg_gz == new_gz:
            end_game()
            return

    new_pos = grid_to_world(new_gx, new_gz)
    new_pos.y = 0.25

    ate = False
    if food_entity:
        food_gx = round(food_entity.position.x / CELL_SIZE)
        food_gz = round(food_entity.position.z / CELL_SIZE)
        if food_gx == new_gx and food_gz == new_gz:
            ate = True

    new_segment = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=new_pos,
        color=color.hex('00ff55') if ate else color.hex('00cc44'),
        shader=lit_with_shadows_shader,
        collider='box'
    )
    snake_segments.insert(0, new_segment)

    if not ate:
        destroy(snake_segments[-1])
        snake_segments.pop()
    else:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = min(current_speed + SPEED_INCREMENT, MAX_SPEED)
        move_interval = 1.0 / current_speed
        speed_text.text = f'Speed: {current_speed / INITIAL_SPEED:.1f}x'
        spawn_food()

    for i, seg in enumerate(snake_segments):
        t = i / max(len(snake_segments) - 1, 1)
        r = 0.0
        g = 0.4 + 0.6 * (1 - t)
        b = 0.1
        seg.color = color.rgb(r * 255, g * 255, b * 255)


create_snake()
spawn_food()

app.run()
