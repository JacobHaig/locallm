from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.003

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.from_hex('#2a2a2a'))

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='plane', scale=(0.05, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#3a3a3a'), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.05),
           position=(0, 0.01, pos), color=color.from_hex('#3a3a3a'), parent=grid_lines)

wall_color = color.from_hex('#555555')
wall_height = 1.0
half = GRID_SIZE // 2 * CELL_SIZE

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
       position=(0, wall_height / 2 - 0.5, half + 0.25), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
       position=(0, wall_height / 2 - 0.5, -half - 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
       position=(half + 0.25, wall_height / 2 - 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
       position=(-half - 0.25, wall_height / 2 - 0.5, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      anchor='center', font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.orange,
                  font='Consolas')

snake_body = []
snake_head_entity = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
grow_pending = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake():
    global snake_body, snake_head_entity, snake_cells, direction, next_direction
    global score, game_over, move_timer, current_speed, grow_pending

    for e in snake_body:
        destroy(e)
    snake_body.clear()
    snake_cells.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        wx, wy, wz = grid_to_world(gx, start_z)
        shade = 0.6 - i * 0.1
        c = color.lerp(color.green, color.dark_green, i / 3)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=(wx, wy, wz), color=c)
        snake_body.append(e)
        snake_cells.append((gx, start_z))

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED
    grow_pending = 0

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    speed_text.text = ''

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_cells)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))

    if not free:
        return

    fx, fz = random.choice(free)
    wx, wy, wz = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, wy, wz), color=color.red)
    food_entity.food_pos = (fx, fz)


def add_segment():
    tail = snake_body[-1]
    gx, gz = snake_cells[-1]
    wx, wy, wz = grid_to_world(gx, gz)
    e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
              position=(wx, wy, wz), color=color.dark_green)
    snake_body.append(e)
    snake_cells.append((gx, gz))


def move_snake():
    global direction, next_direction, score, game_over, current_speed, grow_pending

    direction = next_direction

    head_gx, head_gz = snake_cells[0]
    dx, dz = direction
    new_gx = head_gx + dx
    new_gz = head_gz + dz

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    if (new_gx, new_gz) in snake_cells:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    snake_cells.insert(0, (new_gx, new_gz))

    wx, wy, wz = grid_to_world(new_gx, new_gz)
    head = snake_body[0]
    head.color = color.lerp(color.green, color.dark_green, 0)
    head.position = (wx, wy, wz)

    for i in range(1, len(snake_body)):
        gx, gz = snake_cells[i]
        wx, wy, wz = grid_to_world(gx, gz)
        t = i / max(len(snake_body) - 1, 1)
        snake_body[i].color = color.lerp(color.green, color.dark_green, min(t, 1.0))
        snake_body[i].position = (wx, wy, wz)

    ate = False
    if food_entity and (new_gx, new_gz) == food_entity.food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}'
        add_segment()
        spawn_food()
        ate = True

    if not ate:
        snake_cells.pop()
        e = snake_body.pop()
        destroy(e)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            create_snake()
        return

    if key in ('up arrow', 'w'):
        if next_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if next_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if next_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if next_direction != (-1, 0):
            next_direction = (1, 0)


create_snake()
app.run()
