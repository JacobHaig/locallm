from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.rgb(34, 120, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 150, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 150, 50),
        parent=grid_lines
    )

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scale in wall_positions:
    Entity(model='cube', position=pos, scale=scale, color=color.rgb(100, 60, 30))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

snake_segments = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def create_snake():
    global snake_segments, snake_direction, next_direction, score, game_over, current_speed, move_timer
    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_z),
            color=color.rgb(0, 200, 0)
        )
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    speed_text.text = ''
    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    pos = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*pos),
        color=color.red
    )
    food_entity.grid_pos = pos


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def update():
    global snake_direction, next_direction, score, game_over, move_timer, current_speed, paused

    if game_over:
        return

    if held_keys['up arrow'] or held_keys['w']:
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        snake_direction = next_direction
        move_snake()


def move_snake():
    global snake_direction, score, current_speed, game_over

    head = snake_segments[0]
    hx, hz = head['grid']
    dx, dz = snake_direction
    new_x = hx + dx
    new_z = hz + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_z)

    for seg in snake_segments:
        if seg['grid'] == new_pos:
            end_game()
            return

    snake_segments.insert(0, {'entity': None, 'grid': new_pos})

    ate = False
    if food_entity and new_pos == food_entity.grid_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        speed_text.text = f'Speed: {1/current_speed:.1f} steps/s'

    if not ate:
        old_seg = snake_segments.pop()
        if old_seg['entity']:
            destroy(old_seg['entity'])

    for i, seg in enumerate(snake_segments):
        if seg['entity'] is None:
            seg['entity'] = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=grid_to_world(*seg['grid']),
                color=color.rgb(0, 200, 0)
            )
        else:
            seg['entity'].position = grid_to_world(*seg['grid'])

        if i == 0:
            seg['entity'].color = color.rgb(0, 255, 0)
        else:
            shade = max(0, 200 - i * 5)
            seg['entity'].color = color.rgb(0, shade, 0)

    if ate:
        spawn_food()


def input(key):
    global game_over
    if key == 'r':
        create_snake()


create_snake()
app.run()
