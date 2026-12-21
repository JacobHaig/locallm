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
DirectionalLight(y=30, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a33'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a33'),
        parent=grid_lines
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5,
                  color=color.yellow, origin=(1, 0.5))

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
paused = False
move_timer = 0.0
current_speed = INITIAL_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_body
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gz = start_z
        snake_body.append((gx, gz))
        wx, wy, wz = grid_to_world(gx, gz)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=(wx, wy, wz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)

    snake_segments[0].color = color.from_hex('#00ff55')
    snake_segments[0].scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.85, CELL_SIZE * 0.95)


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
    wx, wy, wz = grid_to_world(fx, fz)

    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, wy, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fz)


def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#666666')
    if food_entity:
        food_entity.color = color.from_hex('#666666')


def restart_game():
    global direction, next_direction, score, game_over, game_over_text
    global move_timer, current_speed, paused
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    paused = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    create_snake()
    spawn_food()


def update_snake():
    global direction, next_direction, score, game_over, current_speed
    global move_timer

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
    wx, wy, wz = grid_to_world(new_x, new_z)

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=(wx, wy, wz),
        color=color.from_hex('#00cc44'),
        shader=lit_with_shadows_shader
    )
    snake_segments.append(new_seg)

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT / 10)
        speed_text.text = f'Speed: {current_speed:.1f}'
        ate = True
        spawn_food()

    if not ate:
        old_seg = snake_segments.pop(0)
        destroy(old_seg)
        snake_body.pop(0)

    for i, seg in enumerate(snake_segments):
        gx, gz = snake_body[i]
        wx, wy, wz = grid_to_world(gx, gz)
        seg.position = (wx, wy, wz)
        if i == len(snake_segments) - 1:
            seg.color = color.from_hex('#00ff55')
            seg.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.85, CELL_SIZE * 0.95)
        else:
            t = i / max(1, len(snake_segments) - 1)
            r = int(0 + t * 0)
            g = int(180 + t * 75)
            b = int(50 + t * 20)
            seg.color = color.rgb(r, g, b)
            seg.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9)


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
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        update_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + abs(sin(time.time * 3)) * 0.2


create_snake()
spawn_food()

app.run()
