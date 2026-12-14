from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

Direction = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=color.red, position=(0, -100, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03), position=(0, 0.01, pos), color=color.rgb(50, 120, 50))
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8, color=color.yellow, origin=(0, 0), enabled=False)

Direction = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=color.red, position=(0, -100, 0))

snake_segments = []
food = None
direction = (1, 0)
next_direction = (1, 0)
move_timer = 0
current_speed = BASE_SPEED
score = 0
game_over = False
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def spawn_food():
    global food
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        return
    fx, fz = random.choice(free_cells)
    if food:
        destroy(food)
    food = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food.grid_x = fx
    food.grid_z = fz


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=grid_to_world(start_x - i, start_z),
            color=color.rgb(0, 180, 0) if i == 0 else color.rgb(0, 140, 0),
            shader=lit_with_shadows_shader
        )
        seg.grid_x = start_x - i
        seg.grid_z = start_z
        snake_segments.append(seg)


def add_segment():
    last = snake_segments[-1]
    seg = Entity(
        model='cube',
        scale=(0.85, 0.85, 0.85),
        position=last.position,
        color=color.rgb(0, 140, 0),
        shader=lit_with_shadows_shader
    )
    seg.grid_x = last.grid_x
    seg.grid_z = last.grid_z
    snake_segments.append(seg)


def reset_game():
    global snake_segments, food, direction, next_direction, move_timer
    global current_speed, score, game_over

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    direction = (1, 0)
    next_direction = (1, 0)
    move_timer = 0
    current_speed = BASE_SPEED
    score = 0
    game_over = False

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            reset_game()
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
    global direction, next_direction, move_timer, current_speed, score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_x = head.grid_x + direction[0]
    new_z = head.grid_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_x and seg.grid_z == new_z:
            end_game()
            return

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].grid_x = snake_segments[i - 1].grid_x
        snake_segments[i].grid_z = snake_segments[i - 1].grid_z
        snake_segments[i].position = grid_to_world(snake_segments[i].grid_x, snake_segments[i].grid_z)

    head.grid_x = new_x
    head.grid_z = new_z
    head.position = grid_to_world(new_x, new_z)

    if food and head.grid_x == food.grid_x and head.grid_z == food.grid_z:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment()
        spawn_food()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)

    if food:
        food.y = 0.4 + abs(sin(time.real_time * 3)) * 0.2
        food.rotation_y += 90 * time.dt


create_snake()
spawn_food()

app.run()
