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

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(180, 60, 40),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.color(180, 30, 60))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0.01, pos), color=color.color(180, 30, 60))

wall_color = color.color(200, 150, 50)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x
        gz = start_z - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.green,
            shader=snake_body_material
        )
        snake_segments.append({'grid': (gx, gz), 'entity': seg})
    snake_direction = (0, 1)
    next_direction = (0, 1)


def occupied_cells():
    return set(seg['grid'] for seg in snake_segments)


def spawn_food():
    global food_entity, food_pos
    if food_entity:
        destroy(food_entity)
    free = []
    occ = occupied_cells()
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occ:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_pos),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.4
    food_entity.rotation_y = 45


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def restart():
    global score, game_over, current_speed, move_timer
    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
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
    global move_timer, snake_direction, next_direction, score, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_segments[0]['grid']
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail which will move)
    body_cells = set(seg['grid'] for seg in snake_segments[:-1])
    if new_head in body_cells:
        end_game()
        return

    # Move snake
    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(*new_head),
        color=color.green,
        shader=snake_body_material
    )

    # Remove tail
    old_tail = snake_segments.pop()
    destroy(old_tail['entity'])

    # Insert new head at front
    snake_segments.insert(0, {'grid': new_head, 'entity': new_seg})

    # Color gradient for body
    for i, seg in enumerate(snake_segments):
        t = i / max(len(snake_segments) - 1, 1)
        seg['entity'].color = color.lerp(color.color(120, 200, 55), color.color(160, 100, 30), t)

    # Head is brighter
    if snake_segments:
        snake_segments[0]['entity'].color = color.color(120, 220, 70)

    # Check food
    if new_head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'

        # Grow: add a segment at the tail position
        tail = snake_segments[-1]['grid']
        grow_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(*tail),
            color=color.green,
            shader=snake_body_material
        )
        snake_segments.append({'grid': tail, 'entity': grow_seg})

        # Speed up
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1.0/current_speed:.1f} steps/s'

        spawn_food()

    # Animate food rotation
    if food_entity:
        food_entity.rotation_y += 90 * time.dt / max(current_speed, 0.01)


create_snake()
spawn_food()

app.run()
