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

Entity(parent=camera.ui, background='black', origin=(-.5, -.5), scale=(1, 1, 1), color=color.color(0, 0, 0.15, alpha=0.5))

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.05, 0), texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.color(30, 60, 25))

grid_lines = Entity(parent=floor, model='plane', scale=(GRID_SIZE * CELL_SIZE + 0.1, 1, GRID_SIZE * CELL_SIZE + 0.1),
                   position=(0, 0.01, 0), color=color.color(0, 0, 0.3, alpha=0.3))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = []
wall_color = color.rgb(80, 80, 100)

walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                     position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, collider='box'))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                     position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, collider='box'))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                     position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, collider='box'))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                     position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, collider='box'))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=(1.2, 1.2), color=color.white, font='VeraMono')
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=(2, 2), color=color.red, origin=(0, 0))
restart_text = Text(text='', position=(0, -0.1), anchor='center', scale=(1.2, 1.2), color=color.white, origin=(0, 0))
speed_text = Text(text='', position=(0.6, 0.45), scale=(1, 1), color=color.gray, font='VeraMono')

snake_body = []
snake_head_entity = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake():
    global snake_body, snake_head_entity, snake_cells, direction, next_direction, score, game_over, move_timer, current_speed, move_interval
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
                       position=pos, color=color.rgb(50, 200, 50), texture='white_cube')
            snake_head_entity = e
        else:
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                       position=pos, color=color.rgb(30, 160, 30), texture='white_cube')
        snake_body.append(e)

    snake_cells = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    restart_text.text = ''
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
        end_game()
        return

    fx, fz = random.choice(free)
    pos = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(pos[0], 0.6, pos[2]), color=color.rgb(220, 50, 50), texture='white_cube')
    food_entity.food_pos = (fx, fz)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    if snake_head_entity:
        snake_head_entity.color = color.rgb(180, 30, 30)


def grow_snake():
    last = snake_body[-1]
    pos = last.position
    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                     position=pos, color=color.rgb(30, 160, 30), texture='white_cube')
    snake_body.append(new_seg)


def animate_food():
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.6 + math.sin(time.time() * 3) * 0.15


def update():
    global direction, next_direction, move_timer, move_interval, score, game_over, current_speed

    animate_food()

    if game_over:
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    direction = next_direction

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0

    head = snake_cells[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_cells:
        end_game()
        return

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_cells)}'

    for i in range(len(snake_body) - 1, 0, -1):
        old_pos = snake_body[i - 1].position
        snake_body[i].position = old_pos

    new_pos = grid_to_world(new_head[0], new_head[1])
    snake_body[0].position = new_pos

    snake_cells.insert(0, new_head)

    if ate:
        grow_snake()
        snake_cells.append(snake_cells[-1])
        spawn_food()
    else:
        snake_cells.pop()


def input(key):
    global direction, next_direction, game_over
    if key == 'r':
        create_snake()


create_snake()

app.run()
