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
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgb(100, 100, 120))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 110, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 110, 50),
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=1.8, color=color.yellow, enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_position = (0, 0)
snake_trail = []


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake():
    global snake_segments, snake_body, snake_position, snake_trail
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    snake_trail = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        wx, wz = grid_to_world(gx, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.rgb(0, 180, 0) if i == 0 else color.rgb(0, 140, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
        snake_body.append((gx, start_z))

    snake_position = (start_x, start_z)
    snake_trail = list(snake_body)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global direction, next_direction, score, game_over, current_speed, move_timer
    global food_entity
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    if food_entity:
        destroy(food_entity)
        food_entity = None
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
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
    global direction, next_direction, score, game_over, current_speed, move_timer
    global snake_position, snake_body, snake_trail

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0
    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    # Wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    # Self collision
    if (new_x, new_z) in snake_body:
        end_game()
        return

    # Move snake: add new head
    wx, wz = grid_to_world(new_x, new_z)
    head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.3, wz),
        color=color.rgb(0, 200, 0),
        shader=lit_with_shadows_shader
    )
    snake_body.insert(0, (new_x, new_z))
    snake_segments.insert(0, head)

    # Check food
    ate = False
    if food_entity and new_x == int((food_entity.x / CELL_SIZE) + GRID_SIZE // 2 - 0.5) and \
       new_z == int((food_entity.z / CELL_SIZE) + GRID_SIZE // 2 - 0.5):
        ate = True

    if not ate:
        # Remove tail
        old_seg = snake_segments.pop()
        snake_body.pop()
        destroy(old_seg)

    # Update colors
    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.rgb(0, 220, 0)
        elif i % 2 == 0:
            seg.color = color.rgb(0, 150, 0)
        else:
            seg.color = color.rgb(0, 120, 0)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)

        # Grow: add a duplicate segment at tail position
        tail_x, tail_z = snake_body[-1]
        twx, twz = grid_to_world(tail_x, tail_z)
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
            position=(twx, CELL_SIZE * 0.3, twz),
            color=color.rgb(0, 120, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(new_seg)
        snake_body.append((tail_x, tail_z))

        spawn_food()

    # Animate food bobbing
    if food_entity:
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


create_snake()
spawn_food()

app.run()
