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
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 150, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 150, 50))

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0.5, 0.5), enabled=False)

snake_segments = []
food_entity = None
snake_body = []
snake_head_entity = None

direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def spawn_food():
    global food_entity
    occupied = set(snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_body, snake_head_entity, direction, next_direction
    global score, game_over, move_timer, current_speed, food_entity

    for seg in snake_body:
        destroy(seg)
    snake_body.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    for i, (gx, gz) in enumerate(snake_segments):
        if i == 0:
            snake_head_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=grid_to_world(gx, gz),
                color=color.rgb(0, 200, 0),
                shader=lit_with_shadows_shader
            )
            snake_body.append(snake_head_entity)
        else:
            shade = max(100, 200 - i * 5)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
                position=grid_to_world(gx, gz),
                color=color.rgb(0, shade, 0),
                shader=lit_with_shadows_shader
            )
            snake_body.append(seg)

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
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


def update(input):
    global direction, next_direction, snake_segments, score, move_timer
    global current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if food_entity:
        food_pos = food_entity.position
        target = grid_to_world(new_x, new_z)
        if (abs(food_pos[0] - target[0]) < 0.1 and abs(food_pos[2] - target[2]) < 0.1):
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
        # Add new segment at tail
        tail = snake_segments[-1]
        shade = max(100, 200 - len(snake_body) * 5)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
            position=grid_to_world(tail[0], tail[1]),
            color=color.rgb(0, shade, 0),
            shader=lit_with_shadows_shader
        )
        snake_body.append(seg)
    else:
        snake_segments.pop()

    # Update positions
    for i, (gx, gz) in enumerate(snake_segments):
        if i < len(snake_body):
            snake_body[i].position = grid_to_world(gx, gz)


init_game()
app.run()
