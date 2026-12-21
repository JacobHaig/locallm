from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
Direction.light.color = color.gray
Direction.light.rotation = (50, -30, 0)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        parent=board,
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos - GRID_SIZE * CELL_SIZE / 2 + pos, 0.01, 0),
        color=color.from_hex('#3a7a33'),
        visible=False
    )

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            x = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            z = (j - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            Entity(
                parent=board,
                model='cube',
                scale=(CELL_SIZE, 0.02, CELL_SIZE),
                position=(x, 0.06, z),
                color=color.from_hex('#357a2e')
            )

wall_color = color.from_hex('#8B4513')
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        world_pos = grid_to_world(gx, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=world_pos,
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})
    snake_direction = RIGHT
    next_direction = RIGHT


def spawn_food():
    global food_entity, food_position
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
    food_position = random.choice(free_cells)
    world_pos = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(world_pos.x, 0.5, world_pos.z),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def restart():
    global game_over, score, current_speed, game_over_text
    game_over = False
    score = 0
    current_speed = BASE_SPEED
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''
    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)
    create_snake()
    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if snake_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if snake_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if snake_direction != LEFT:
            next_direction = RIGHT


def update():
    global move_timer, score, current_speed, game_over, snake_direction, next_direction

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_segments[0]
    new_gx = head['grid'][0] + int(snake_direction.x)
    new_gz = head['grid'][1] + int(snake_direction.z)

    # Check wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    for seg in snake_segments:
        if seg['grid'] == (new_gx, new_gz):
            end_game()
            return

    # Move snake
    new_world = grid_to_world(new_gx, new_gz)

    # Check food
    ate = (new_gx == food_position[0] and new_gz == food_position[1])

    if not ate:
        # Remove tail
        tail = snake_segments.pop()
        destroy(tail['entity'])

    # Add new head segment
    head_color = color.from_hex('#00ff55')
    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=new_world,
        color=head_color,
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, {'entity': new_seg, 'grid': (new_gx, new_gz)})

    # Update colors
    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg['entity'].color = color.from_hex('#00ff55')
        else:
            t = i / max(len(snake_segments) - 1, 1)
            r = max(0, int(0 * (1 - t) + 0 * t))
            g = max(0, int(204 * (1 - t) + 100 * t))
            b = max(0, int(68 * (1 - t) + 30 * t))
            seg['entity'].color = color.rgb(r, g, b)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()


create_snake()
spawn_food()

app.run()
