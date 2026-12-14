from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.01, 0), color=color.color(80, 50, 0.4),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               shader=lit_with_shadows_shader)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_color = color.color(200, 60, 0.5)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            wx = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (j - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            Entity(model='plane', scale=(CELL_SIZE * 0.95, 1, CELL_SIZE * 0.95),
                   position=(wx, 0.005, wz), color=color.color(80, 50, 0.45),
                   shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_material = lit_with_shadows_shader
snake_entities = []
food_entity = None
snake_body = []
snake_direction = [1, 0, 0]
pending_direction = [1, 0, 0]
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                   position=(wx, CELL_SIZE * 0.35, wz), color=color.color(120, 80, 0.8),
                   shader=snake_material)
        eye_l = Entity(model='sphere', scale=0.15, position=(-0.2, 0.15, 0.3),
                       color=color.black, parent=e)
        eye_r = Entity(model='sphere', scale=0.15, position=(0.2, 0.15, 0.3),
                       color=color.black, parent=e)
    else:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                   position=(wx, CELL_SIZE * 0.3, wz), color=color.color(120, 60, 0.6),
                   shader=snake_material)
    return e


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
                         position=(wx, CELL_SIZE * 0.5, wz), color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def init_game():
    global snake_body, snake_entities, snake_direction, pending_direction
    global score, game_over, move_timer, current_speed, food_entity

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    snake_direction = [1, 0, 0]
    pending_direction = [1, 0, 0]
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    for i, (gx, gz) in enumerate(snake_body):
        e = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update_direction(new_dir):
    global pending_direction
    opposite = [-snake_direction[0], -snake_direction[1], -snake_direction[2]]
    if new_dir != opposite:
        pending_direction = new_dir


def input(key):
    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        update_direction([0, 0, 1])
    elif key in ('down arrow', 's'):
        update_direction([0, 0, -1])
    elif key in ('left arrow', 'a'):
        update_direction([-1, 0, 0])
    elif key in ('right arrow', 'd'):
        update_direction([1, 0, 0])


def move_snake():
    global snake_body, snake_entities, snake_direction, pending_direction
    global score, current_speed, move_timer

    snake_direction = pending_direction[:]

    head_x, head_z = snake_body[0]
    new_x = head_x + snake_direction[0]
    new_z = head_z + snake_direction[2]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)

    if food_entity and new_x == int((food_entity.x + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE) and \
       new_z == int((food_entity.z + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        snake_body.pop()

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    for i, (gx, gz) in enumerate(snake_body):
        e = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_entities.append(e)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.5 + abs(sin(time.time * 3)) * 0.2


init_game()
app.run()
