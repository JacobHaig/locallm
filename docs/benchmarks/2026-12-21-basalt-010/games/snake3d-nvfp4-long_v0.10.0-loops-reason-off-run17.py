from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                      color=color.red)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.yellow)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake():
    global snake_segments, snake_body, direction, next_direction, score, game_over, current_speed
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        wx, wz = grid_to_world(start_x, gz)
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
                     position=(wx, CELL_SIZE * 0.3, wz),
                     color=color.from_hex('#44aa44'),
                     shader=lit_with_shadows_shader)
        snake_segments.append(seg)
        snake_body.append((start_x, gz))

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    free_cells = []
    occupied = set(snake_body)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.red,
                         shader=lit_with_shadows_shader)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def input(key):
    global direction, next_direction, game_over, paused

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


def update(input):
    global move_timer, direction, next_direction, score, game_over, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))
    wx, wz = grid_to_world(new_x, new_z)

    head_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                      position=(wx, CELL_SIZE * 0.35, wz),
                      color=color.from_hex('#228B22'),
                      shader=lit_with_shadows_shader)
    snake_segments.append(head_seg)

    if snake_segments:
        old_head = snake_segments[-2]
        old_head.color = color.from_hex('#44aa44')
        old_head.scale_y = CELL_SIZE * 0.6
        old_head.y = CELL_SIZE * 0.3

    if food_entity and new_x == int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5) and \
       new_z == int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {current_speed:.1f}'
        destroy(food_entity)
        food_entity = None
        spawn_food()
    else:
        if len(snake_body) > 1:
            old_seg = snake_body.pop(0)
            if snake_segments:
                destroy(snake_segments.pop(0))


create_snake()
app.run()
