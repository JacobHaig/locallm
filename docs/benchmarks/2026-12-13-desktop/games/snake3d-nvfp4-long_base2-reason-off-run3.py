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

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(28, 100, 28)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(28, 100, 28)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.2, color=color.yellow,
                    origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_body_entities = []
head_entity = None


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_body_entities, head_entity, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]
    snake_direction = (0, 1)
    next_direction = (0, 1)

    if head_entity:
        destroy(head_entity)
    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []

    head_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(*snake_segments[0]),
        color=color.rgb(0, 200, 0),
        shader=lit_with_shadows_shader
    )

    for i in range(1, len(snake_segments)):
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=grid_to_world(*snake_segments[i]),
            color=color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global score, game_over, current_speed, move_timer
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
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


def update(input):
    global snake_direction, next_direction, move_timer, current_speed, score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_head = (head_x + dx, head_z + dz)

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if new_head in snake_segments:
        end_game()
        return

    # Move snake
    snake_segments.insert(0, new_head)

    # Check food
    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        spawn_food()
    else:
        snake_segments.pop()

    # Update head position
    head_entity.position = grid_to_world(*snake_segments[0])

    # Update body
    while len(snake_body_entities) < len(snake_segments) - 1:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=(0, -10, 0),
            color=color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)

    for i, seg in enumerate(snake_segments[1:]):
        if i < len(snake_body_entities):
            snake_body_entities[i].position = grid_to_world(*seg)

    # Animate food
    if food_entity:
        food_entity.y = 0.4 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


create_snake()
spawn_food()

app.run()
