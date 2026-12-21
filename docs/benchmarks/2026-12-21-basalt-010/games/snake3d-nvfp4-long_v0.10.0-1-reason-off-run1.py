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

EditorCamera()

cam = Camera(position=(0, 22, -18), rotation=(50, 0, 0), fov=60,
             shader=lit_with_shadows_shader)

DirectionalLight(y=30, shadows=True, rotation=(50, 0, 0))
AmbientLight(intensity=0.4)

floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               position=(0, -0.5, 0), color=color.rgb(34, 85, 34),
               texture_scale=(GRID_SIZE, GRID_SIZE),
               shader=lit_with_shadows_shader)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE / 2 + i
    h = Entity(model='plane', scale=(GRID_SIZE, 1, 0.02),
               position=(0, 0.01, pos), color=color.rgba(25, 65, 25, 100),
               unlit=True)
    v = Entity(model='plane', scale=(0.02, 1, GRID_SIZE),
               position=(pos, 0.01, 0), color=color.rgba(25, 65, 25, 100),
               unlit=True)

wall_color = color.rgb(80, 80, 80)
wall_height = 1.0
wall_thickness = 0.5
half = GRID_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2 - 0.5, half + wall_thickness / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2 - 0.5, -half - wall_thickness / 2),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2 - 0.5, 0),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2 - 0.5, 0),
           color=wall_color, shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin=(0, 0),
                      scale=3, color=color.red, font='Consolas')
restart_text = Text(text='', position=(0, -0.15), origin=(0, 0),
                    scale=1.5, color=color.yellow, font='Consolas')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
move_interval = 1.0 / current_speed

snake_head_material = lit_with_shadows_shader
snake_body_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    x = gx - GRID_SIZE / 2 + 0.5
    z = gz - GRID_SIZE / 2 + 0.5
    return (x, 0, z)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        wx, wy, wz = grid_to_world(gx, start_z)
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                     position=(wx, 0.05, wz),
                     color=color.lime if i == 0 else color.green,
                     shader=snake_body_material)
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})


def create_food():
    global food_entity, food_position
    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wy, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                         position=(wx, 0.05, wz),
                         color=color.red, shader=lit_with_shadows_shader)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def restart_game():
    global snake_segments, snake_direction, next_direction, food_entity
    global food_position, score, game_over, move_timer, current_speed, move_interval
    global game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg['entity'])
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    create_snake()
    create_food()


def update_speed():
    global current_speed, move_interval
    current_speed = min(INITIAL_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
    move_interval = 1.0 / current_speed


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def move_snake():
    global snake_direction, next_direction, score, food_position, food_entity

    snake_direction = next_direction
    dx, dz = snake_direction

    head = snake_segments[0]
    new_gx = head['grid'][0] + dx
    new_gz = head['grid'][1] + dz

    # Check wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail tip since it will move)
    for i, seg in enumerate(snake_segments):
        if seg['grid'] == (new_gx, new_gz):
            # Allow moving into tail position if not growing
            if i < len(snake_segments) - 1:
                end_game()
                return

    # Check food
    eating = (new_gx == food_position[0] and new_gz == food_position[1])

    # Move body segments
    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i]['grid'] = snake_segments[i - 1]['grid']
        wx, wy, wz = grid_to_world(*snake_segments[i]['grid'])
        snake_segments[i]['entity'].position = (wx, 0.05, wz)

    # Move head
    head['grid'] = (new_gx, new_gz)
    wx, wy, wz = grid_to_world(new_gx, new_gz)
    head['entity'].position = (wx, 0.05, wz)

    if eating:
        # Grow: add new segment at tail position
        tail = snake_segments[-1]
        new_seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                         position=tail['entity'].position,
                         color=color.green, shader=snake_body_material)
        snake_segments.append({'entity': new_seg, 'grid': tail['grid']})

        score += 1
        score_text.text = f'Score: {score}'
        update_speed()
        create_food()


def update(dt):
    global move_timer

    if game_over:
        return

    move_timer += dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        move_snake()

    # Animate food
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * dt
        food_entity.y = 0.05 + 0.15 * abs(sin(time.real_time * 3))


create_snake()
create_food()

app.run()
