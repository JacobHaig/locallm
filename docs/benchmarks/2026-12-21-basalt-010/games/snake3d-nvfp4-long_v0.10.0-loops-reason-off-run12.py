from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(160, 40, 0.6),
    shader=lit_with_shadows_shader,
    double_sided=True
)

grid_line_color = color.color(160, 30, 0.75)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.color(200, 70, 0.5)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=2,
                      color=color.red, origin=(0.5, 0.5), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.orange, origin=(-0.5, 0.5))

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_body, occupied
    start_x, start_y = GRID_SIZE // 2, GRID_SIZE // 2
    snake_body = [(start_x, start_y), (start_x, start_y - 1), (start_x, start_y - 2)]
    occupied = set(snake_body)
    for i, (gx, gy) in enumerate(snake_body):
        if i == 0:
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                         position=grid_to_world(gx, gy),
                         color=color.color(120, 80, 0.7),
                         shader=lit_with_shadows_shader)
        else:
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
                         position=grid_to_world(gx, gy),
                         color=color.color(120, 70, 0.5 + i * 0.02),
                         shader=lit_with_shadows_shader)
        snake_segments.append(seg)


def spawn_food():
    global food_entity
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=grid_to_world(fx, fy),
                         color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.y = 0.35


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def restart():
    global snake_segments, snake_body, direction, next_direction, score
    global game_over, move_timer, current_speed, occupied, food_entity
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake_segments = []
    snake_body = []
    occupied = set()
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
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
    global direction, next_direction, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in occupied:
        end_game()
        return

    ate = False
    if food_entity:
        fx = int((food_entity.position.x / CELL_SIZE) + GRID_SIZE / 2)
        fy = int((food_entity.position.z / CELL_SIZE) + GRID_SIZE / 2)
        if (new_x, new_y) == (fx, fy):
            ate = True

    snake_body.insert(0, (new_x, new_y))
    occupied.add((new_x, new_y))

    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
                     position=grid_to_world(new_x, new_y),
                     color=color.color(120, 70, 0.5),
                     shader=lit_with_shadows_shader)
    snake_segments.insert(0, new_seg)

    if not ate:
        old = snake_body.pop()
        occupied.discard(old)
        old_seg = snake_segments.pop()
        destroy(old_seg)
    else:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        seg.animate_position(grid_to_world(gx, gy), duration=current_speed,
                             curve=curve.linear)

    if food_entity:
        food_entity.rotation_y += 90
        food_entity.y = 0.35 + abs(sin(time.real_time * 3)) * 0.15


create_snake()
spawn_food()

app.run()
