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

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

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
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2
wall_color = color.rgb(100, 60, 30)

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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center', scale=3,
                      color=color.red, visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=2, color=color.yellow, visible=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
speed = INITIAL_SPEED
move_timer = 0.0
game_over = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.rgb(0, 200, 50),
            shader=lit_with_shadows_shader
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.rgb(0, 160, 40),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.visible = True
    restart_text.visible = True


def restart_game():
    global snake_body, snake_direction, next_direction, score, speed
    global move_timer, game_over, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (10, 11), (10, 12)]
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    speed = INITIAL_SPEED
    move_timer = 0.0
    game_over = False
    game_over_text.visible = False
    restart_text.visible = False
    score_text.text = 'Score: 0'

    for i, (gx, gz) in enumerate(snake_body):
        snake_segments.append(create_snake_segment(gx, gz, is_head=(i == 0)))

    spawn_food()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if next_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if next_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if next_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if next_direction != (-1, 0):
            next_direction = (1, 0)


def update(input_dt):
    global move_timer, snake_direction, next_direction, score, speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_head = (head_x + dx, head_z + dz)

    nx, nz = new_head
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)

    ate = (new_head == food_position)
    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)
        spawn_food()
    else:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        gx, gz = snake_body[i]
        wx, wz = grid_to_world(gx, gz)
        if i == 0:
            seg.position = (wx, CELL_SIZE * 0.35, wz)
        else:
            seg.position = (wx, CELL_SIZE * 0.3, wz)

    while len(snake_segments) < len(snake_body):
        idx = len(snake_segments)
        snake_segments.append(create_snake_segment(snake_body[idx][0], snake_body[idx][1]))

    if food_entity:
        food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.time * 3))
        food_entity.rotation_y += 90 * time.dt


snake_body = [(10, 10), (10, 11), (10, 12)]
for i, (gx, gz) in enumerate(snake_body):
    snake_segments.append(create_snake_segment(gx, gz, is_head=(i == 0)))

spawn_food()

app.run()
