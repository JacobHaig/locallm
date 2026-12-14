from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, 22)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    double_sided=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    Entity(
        model='cube',
        position=(i - 0.5, 0.01, GRID_SIZE / 2 - 0.5),
        scale=(0.04, 0.02, GRID_SIZE),
        color=color.rgb(50, 140, 50),
        unlit=True
    )
    Entity(
        model='cube',
        position=(GRID_SIZE / 2 - 0.5, 0.01, i - 0.5),
        scale=(GRID_SIZE, 0.02, 0.04),
        color=color.rgb(50, 140, 50),
        unlit=True
    )

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
walls = [
    Entity(model='cube', position=(-1, wall_h / 2 - 0.5, GRID_SIZE / 2 - 0.5),
           scale=(0.5, wall_h, GRID_SIZE + 1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', position=(GRID_SIZE, wall_h / 2 - 0.5, GRID_SIZE / 2 - 0.5),
           scale=(0.5, wall_h, GRID_SIZE + 1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', position=(GRID_SIZE / 2 - 0.5, wall_h / 2 - 0.5, -1),
           scale=(GRID_SIZE + 1, wall_h, 0.5), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', position=(GRID_SIZE / 2 - 0.5, wall_h / 2 - 0.5, GRID_SIZE),
           scale=(GRID_SIZE + 1, wall_h, 0.5), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_body_material = color.rgb(0, 200, 0)
snake_head_material = color.rgb(0, 255, 80)


def grid_to_world(gx, gz):
    return (gx * CELL_SIZE, 0.25, gz * CELL_SIZE)


def create_snake():
    global snake_segments, snake_entities, direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
    direction = (1, 0)
    next_direction = (1, 0)

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    for i, (gx, gz) in enumerate(snake_segments):
        col = snake_head_material if i == 0 else snake_body_material
        e = Entity(
            model='cube',
            position=grid_to_world(gx, gz),
            scale=(0.9, 0.5, 0.9),
            color=col,
            shader=lit_with_shadows_shader
        )
        snake_entities.append(e)


def spawn_food():
    global food_entity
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

    fx, fz = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(fx, fz),
        scale=(0.7, 0.7, 0.7),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.35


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
    current_speed = SPEED_START
    move_timer = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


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
    global direction, next_direction, score, game_over, move_timer, current_speed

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
        fx, fz = int(food_entity.x), int(food_entity.z)
        if new_x == fx and new_z == fz:
            ate = True
            score += 1
            score_text.text = f'Score: {score}'
            current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    if not ate:
        snake_segments.pop()

    while len(snake_entities) < len(snake_segments):
        e = Entity(
            model='cube',
            scale=(0.9, 0.5, 0.9),
            shader=lit_with_shadows_shader
        )
        snake_entities.append(e)

    for i, (gx, gz) in enumerate(snake_segments):
        e = snake_entities[i]
        e.position = grid_to_world(gx, gz)
        if i == 0:
            e.color = snake_head_material
        else:
            e.color = snake_body_material

    if ate:
        spawn_food()


create_snake()
spawn_food()
app.run()
