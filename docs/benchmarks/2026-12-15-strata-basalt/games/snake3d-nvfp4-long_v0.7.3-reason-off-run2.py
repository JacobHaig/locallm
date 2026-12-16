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

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True)

lit_with_shadows_shader = lit_with_shadows_shader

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
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 100, 100)
wall_height = 0.5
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_body_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_head(gx, gz):
    wx, wz = grid_to_world(gx, gz)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(0, 200, 50),
        shader=lit_with_shadows_shader
    )
    return e


def create_snake_body(gx, gz):
    wx, wz = grid_to_world(gx, gz)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
        position=(wx, CELL_SIZE * 0.3, wz),
        color=color.rgb(0, 160, 40),
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        return
    fx, fz = random.choice(free_cells)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_body_entities, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for e in snake_body_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body_entities = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))

    head_entity = create_snake_head(*snake_segments[0])
    snake_body_entities.append(head_entity)

    for i in range(1, len(snake_segments)):
        body_entity = create_snake_body(*snake_segments[i])
        snake_body_entities.append(body_entity)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(dt):
    global direction, next_direction, score, game_over, move_timer, current_speed, occupied

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head_x, head_z = snake_segments[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    wx, wz = grid_to_world(new_x, new_z)
    snake_body_entities[0].position = (wx, CELL_SIZE * 0.35, wz)

    new_body = create_snake_body(*snake_segments[1])
    snake_body_entities.insert(0, new_body)

    food_pos = None
    if food_entity:
        food_pos = (
            int(food_entity.x / CELL_SIZE + GRID_SIZE / 2),
            int(food_entity.z / CELL_SIZE + GRID_SIZE / 2)
        )

    if (new_x, new_z) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        tail = snake_segments.pop()
        occupied.discard(tail)
        if snake_body_entities:
            destroy(snake_body_entities.pop())

    for i in range(len(snake_segments)):
        gx, gz = snake_segments[i]
        wx, wz = grid_to_world(gx, gz)
        if i == 0:
            snake_body_entities[i].position = (wx, CELL_SIZE * 0.35, wz)
        else:
            snake_body_entities[i].position = (wx, CELL_SIZE * 0.3, wz)


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


init_game()
app.run()
