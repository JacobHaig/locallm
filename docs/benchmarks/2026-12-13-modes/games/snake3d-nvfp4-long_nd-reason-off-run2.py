from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 100, 100)
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='Consolas')
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.light_gray,
                  font='Consolas')

snake_segments = []
snake_body_entities = []
food_entity = None
snake_direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
move_interval = 1.0 / INITIAL_SPEED
current_speed = INITIAL_SPEED


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def create_snake():
    global snake_segments, snake_body_entities, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]
    snake_direction = (0, 1)
    next_direction = (0, 1)

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []

    for i, (gx, gz) in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(gx, gz)
        if i == 0:
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(wx, wy, wz), color=color.rgb(0, 200, 0),
                       shader=lit_with_shadows_shader)
        else:
            shade = max(80, 200 - i * 5)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                       position=(wx, wy, wz), color=color.rgb(0, shade, 0),
                       shader=lit_with_shadows_shader)
        snake_body_entities.append(e)


def get_occupied():
    return set(snake_segments)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    occupied = get_occupied()
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        return
    fx, fz = random.choice(free_cells)
    wx, wy, wz = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, wy, wz), color=color.rgb(255, 50, 50),
                         shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def update_score():
    global score
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.1f}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global score, game_over, move_timer, current_speed, move_interval
    global snake_direction, next_direction
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed
    move_timer = 0
    game_over_text.enabled = False
    restart_text.enabled = False
    update_score()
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


def move_snake():
    global snake_direction, next_direction, score, current_speed, move_interval, game_over

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_head = (new_x, new_z)
    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    wx, wy, wz = grid_to_world(new_x, new_z)

    if food_entity and abs(wx - food_entity.x) < 0.1 and abs(wz - food_entity.z) < 0.1:
        score += 1
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        move_interval = 1.0 / current_speed
        update_score()
        spawn_food()
    else:
        snake_segments.pop()

    while len(snake_body_entities) < len(snake_segments):
        idx = len(snake_body_entities)
        shade = max(80, 200 - idx * 5)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                   position=(0, -10, 0), color=color.rgb(0, shade, 0),
                   shader=lit_with_shadows_shader)
        snake_body_entities.append(e)

    for i, (gx, gz) in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(gx, gz)
        e = snake_body_entities[i]
        e.x = wx
        e.y = wy
        e.z = wz
        if i == 0:
            e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            e.color = color.rgb(0, 200, 0)
        else:
            e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
            shade = max(80, 200 - i * 5)
            e.color = color.rgb(0, shade, 0)


food_time = 0


def update(input):
    global move_timer, food_time

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        move_snake()

    if food_entity:
        food_time += time.dt
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.15 * abs(sin(food_time * 3))


create_snake()
spawn_food()
update_score()

app.run()
