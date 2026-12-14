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

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.2, GRID_SIZE * CELL_SIZE),
    y=-0.1,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03),
        y=0.01,
        z=pos,
        color=color.rgb(50, 140, 50)
    )
    v_line = Entity(
        model='cube',
        scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE),
        y=0.01,
        x=pos,
        color=color.rgb(50, 140, 50)
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5, color=color.white,
                  origin=(1, 0.5))

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
head_entity = None


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    fx, fy = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fy)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35 + 0.1, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = CELL_SIZE * 0.45


def create_snake():
    global snake_segments, head_entity
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        wx, wz = grid_to_world(gx, start_y)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425 + 0.1, wz),
            color=color.lime,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
    head_entity = snake_segments[0]
    head_entity.color = color.green


def clear_snake():
    global snake_segments, head_entity
    for seg in snake_segments:
        if seg:
            destroy(seg)
    snake_segments = []
    head_entity = None


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    if food_entity:
        destroy(food_entity)
        food_entity = None


def restart_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity

    game_over = False
    game_over_text.enabled = False
    restart_text.enabled = False

    clear_snake()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0.0

    snake_body = [
        (GRID_SIZE // 2, GRID_SIZE // 2),
        (GRID_SIZE // 2 - 1, GRID_SIZE // 2),
        (GRID_SIZE // 2 - 2, GRID_SIZE // 2),
    ]

    create_snake()
    spawn_food()
    update_score_text()


def update_score_text():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.1f}'


def add_segment():
    tail = snake_body[-1]
    wx, wz = grid_to_world(tail[0], tail[1])
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(wx, CELL_SIZE * 0.425 + 0.1, wz),
        color=color.lime,
        shader=lit_with_shadows_shader
    )
    snake_segments.append(seg)
    snake_body.append(tail)


def update_positions():
    for i, (gx, gy) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gy)
        if i < len(snake_segments) and snake_segments[i]:
            snake_segments[i].position = (wx, CELL_SIZE * 0.425 + 0.1, wz)
            if i == 0:
                snake_segments[i].color = color.green
            else:
                t = i / max(len(snake_body) - 1, 1)
                r = int(50 + 100 * t)
                g = int(200 - 100 * t)
                snake_segments[i].color = color.rgb(r, g, 30)


def input(key):
    global direction, next_direction

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity

    if game_over:
        return

    move_timer += time.dt
    interval = 1.0 / current_speed

    if move_timer < interval:
        return

    move_timer -= interval

    direction = next_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_y)

    if new_pos in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, new_pos)

    if food_entity:
        fx, fy = grid_to_world(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5,
                               food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5)
        food_gx = round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5)
        food_gy = round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5)

        if new_pos == (food_gx, food_gy):
            score += 1
            current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
            update_score_text()
            add_segment()
            spawn_food()
        else:
            snake_body.pop()
    else:
        snake_body.pop()

    update_positions()


restart_game()
app.run()
