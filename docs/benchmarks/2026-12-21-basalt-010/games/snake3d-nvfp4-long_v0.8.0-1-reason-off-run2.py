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

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
DirectionalLight(y=20, rotation=(-30, 120, 0), color=color.color(200, 0.3, 0.8))
AmbientLight(color=color.rgb(80, 80, 100))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

wall_color = color.rgb(60, 60, 60)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
                     position=(0, wall_height / 2, half + 0.1), color=wall_color))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
                     position=(0, wall_height / 2, -half - 0.1), color=wall_color))
walls.append(Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
                     position=(half + 0.1, wall_height / 2, 0), color=wall_color))
walls.append(Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
                     position=(-half - 0.1, wall_height / 2, 0), color=wall_color))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                             position=(pos, 0.01, 0), color=color.rgb(50, 100, 50)))
    grid_lines.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                             position=(0, 0.01, pos), color=color.rgb(50, 100, 50)))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.35), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.orange,
                  origin=(-0.5, 0.5))

snake_body = []
snake_head_entity = None
food_entity = None
snake_cells = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def create_snake():
    global snake_body, snake_head_entity, snake_cells, direction, next_direction
    global score, game_over, move_timer, current_speed

    for e in snake_body:
        destroy(e)
    if snake_head_entity:
        destroy(snake_head_entity)

    snake_body = []
    snake_cells = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z - i
        wx, wy, wz = grid_to_world(start_x, gz)
        shade = 0.7 - i * 0.1
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=(wx, wy, wz),
            color=color.rgb(int(30 * shade), int(200 * shade), int(30 * shade)),
            shader=lit_with_shadows_shader
        )
        snake_body.append(e)
        snake_cells.append((start_x, gz))

    head_wx, head_wy, head_wz = grid_to_world(start_x, start_z)
    snake_head_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=(head_wx, head_wy, head_wz),
        color=color.rgb(50, 255, 50),
        shader=lit_with_shadows_shader
    )

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_cells)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    wx, wy, wz = grid_to_world(fx, fz)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, wy, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, next_direction, move_timer, current_speed, score, game_over

    if game_over:
        if held_keys['r']:
            create_snake()
            spawn_food()
        return

    if held_keys['escape']:
        application.quit()

    if not held_keys['up'] and not held_keys['w'] and not held_keys['down'] and not held_keys['s'] \
            and not held_keys['left'] and not held_keys['a'] and not held_keys['right'] and not held_keys['d']:
        pass

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


def input(key):
    global direction, next_direction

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


def move_snake():
    global direction, next_direction, score, current_speed

    direction = next_direction

    head_x, head_z = snake_cells[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_cells:
        end_game()
        return

    ate = False
    if food_entity:
        food_pos = (round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5),
                    round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        if (new_x, new_z) == food_pos:
            ate = True

    old_tail = snake_cells[-1]

    snake_cells.insert(0, (new_x, new_z))

    if not ate:
        snake_cells.pop()

    for i, (cx, cz) in enumerate(snake_cells):
        wx, wy, wz = grid_to_world(cx, cz)
        if i == 0:
            snake_head_entity.position = (wx, wy, wz)
        else:
            idx = i - 1
            if idx < len(snake_body):
                snake_body[idx].position = (wx, wy, wz)

    if ate:
        score += 10
        score_text.text = f'Score: {score}'

        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}'

        tail_cx, tail_cz = snake_cells[-1]
        twx, twy, twz = grid_to_world(tail_cx, tail_cz)
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=(twx, twy, twz),
            color=color.rgb(21, 140, 21),
            shader=lit_with_shadows_shader
        )
        snake_body.append(new_seg)

        spawn_food()


create_snake()
spawn_food()

app.run()
