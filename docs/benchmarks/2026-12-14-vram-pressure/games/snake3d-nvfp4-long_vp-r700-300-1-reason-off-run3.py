from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

DirectionalLight('directional light', direction=(-1, -2, 1), shadows=True)
AmbientLight(color=color.rgba(100, 100, 100, 255))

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
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.rgb(80, 80, 80),
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0.5, 0.5), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=pos,
            color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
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
    pos = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(pos.x, 0.5, pos.z),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def restart():
    global game_over, score, current_speed, move_timer
    game_over = False
    score = 0
    current_speed = INITIAL_SPEED
    move_timer = 0
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over, paused

    if key == 'r':
        restart()
        return

    if game_over:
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
        if snake_direction != RIGHT and snake_direction != LEFT:
            next_direction = RIGHT


def move_snake():
    global snake_direction, next_direction, score, current_speed, food_position

    snake_direction = next_direction

    head = snake_segments[0]
    head_gx, head_gz = head['grid']
    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    # Check wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    for seg in snake_segments:
        if seg['grid'] == (new_gx, new_gz):
            end_game()
            return

    # Check food
    ate = (new_gx == food_position[0] and new_gz == food_position[1])

    # Move segments
    new_pos = grid_to_world(new_gx, new_gz)

    if not ate:
        # Remove tail
        tail = snake_segments.pop()
        destroy(tail['entity'])

    # Insert new head
    new_head_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=new_pos,
        color=color.rgb(0, 200, 0),
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, {'entity': new_head_entity, 'grid': (new_gx, new_gz)})

    # Update colors
    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg['entity'].color = color.rgb(0, 220, 0)
        else:
            shade = max(100, 180 - i * 5)
            seg['entity'].color = color.rgb(0, shade, 0)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    # Rotate food for visual effect
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
