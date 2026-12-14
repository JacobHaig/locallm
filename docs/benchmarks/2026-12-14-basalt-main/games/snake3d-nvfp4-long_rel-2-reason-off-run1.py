from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

snake_mat = lit_with_shadows_shader
food_mat = lit_with_shadows_shader
wall_mat = lit_with_shadows_shader
floor_mat = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=floor_mat
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.rgb(50, 110, 50),
        parent=grid_lines,
        shader=floor_mat
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, offset),
        color=color.rgb(50, 110, 50),
        parent=grid_lines,
        shader=floor_mat
    )

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
wall_t = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
           position=(0, wall_h / 2, -half - wall_t / 2), color=wall_color, shader=wall_mat),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
           position=(0, wall_h / 2, half + wall_t / 2), color=wall_color, shader=wall_mat),
    Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_t / 2, wall_h / 2, 0), color=wall_color, shader=wall_mat),
    Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
           position=(half + wall_t / 2, wall_h / 2, 0), color=wall_color, shader=wall_mat),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.8, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0.05), origin=(0.5, 0.5),
                      scale=2.5, color=color.rgb(255, 60, 60), font='Consolas',
                      background=True)
restart_text = Text(text='', position=(0, -0.12), origin=(0.5, 0.5),
                    scale=1.5, color=color.white, font='Consolas')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
pending_growth = 0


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
            shader=snake_mat
        )
        eye_l = Entity(model='sphere', scale=0.15, position=(-0.2, 0.15, -0.35),
                       color=color.white, parent=seg)
        eye_r = Entity(model='sphere', scale=0.15, position=(0.2, 0.15, -0.35),
                       color=color.white, parent=seg)
        pupil_l = Entity(model='sphere', scale=0.08, position=(-0.2, 0.15, -0.42),
                         color=color.black, parent=seg)
        pupil_r = Entity(model='sphere', scale=0.08, position=(0.2, 0.15, -0.42),
                         color=color.black, parent=seg)
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.rgb(30, 160, 50),
            shader=snake_mat
        )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    wx, wz = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(220, 40, 40),
        shader=food_mat
    )


def init_game():
    global snake_segments, snake_direction, next_direction, food_entity, food_pos
    global score, game_over, move_timer, current_speed, pending_growth

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED
    pending_growth = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))

    for idx, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    spawn_food()
    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    restart_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_direction(key):
    global next_direction
    if game_over:
        return
    opposite = (-snake_direction[0], -snake_direction[1])
    if key == 'up' or key == 'w':
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key == 'down' or key == 's':
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key == 'left' or key == 'a':
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key == 'right' or key == 'd':
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def input(key):
    if key == 'r':
        if game_over:
            init_game()
        return
    update_direction(key)


def move_snake():
    global snake_segments, snake_direction, next_direction, score
    global current_speed, pending_growth, food_pos

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    new_x = head_x + snake_direction[0]
    new_z = head_z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments[1:] if pending_growth == 0 else snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = (new_x == food_pos[0] and new_z == food_pos[1])
    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        pending_growth += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    if pending_growth > 0:
        pending_growth -= 1
    else:
        snake_segments.pop()

    for idx in range(len(snake_segments)):
        destroy(snake_segments[idx].entity if hasattr(snake_segments[idx], 'entity') else None)

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    new_snake = []
    hx = head_x
    hz = head_z

    for i in range(score // 10 + 3):
        gx = hx - i * snake_direction[0]
        gz = hz - i * snake_direction[1]
        if 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE:
            new_snake.append((gx, gz))

    for idx, (gx, gz) in enumerate(new_snake):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    snake_segments = new_snake


def update():
    global move_timer
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.15


init_game()
app.run()
