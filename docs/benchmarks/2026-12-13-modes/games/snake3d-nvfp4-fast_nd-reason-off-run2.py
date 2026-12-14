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
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0
snake_body_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.45, wz),
            color=color.rgb(0, 200, 50),
            shader=snake_body_material,
            collider='box'
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425, wz),
            color=color.rgb(0, 160, 50),
            shader=snake_body_material
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free_cells.append((gx, gz))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader,
        collider='box'
    )


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, current_speed, move_timer
    global food_entity, food_position

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        seg.x = gx
        seg.z = gz
        snake_segments.append(seg)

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


def update():
    global snake_direction, next_direction, score, game_over
    global current_speed, move_timer

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        snake_direction = next_direction
        move_snake()


def move_snake():
    global snake_direction, score, current_speed

    head = snake_segments[0]
    dx, dz = snake_direction
    new_x = head.x + dx
    new_z = head.z + dz

    # Wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    # Self collision
    for seg in snake_segments:
        if seg.x == new_x and seg.z == new_z:
            end_game()
            return

    # Move all segments visually (shift positions)
    old_positions = [(s.x, s.z) for s in snake_segments]

    # Create new head
    new_head = create_snake_segment(new_x, new_z, is_head=True)
    new_head.x = new_x
    new_head.z = new_z

    # Check food
    ate = False
    if food_position and new_x == food_position[0] and new_z == food_position[1]:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)

    # Insert new head at beginning
    snake_segments.insert(0, new_head)

    # Remove tail if not eating
    if not ate:
        tail = snake_segments.pop()
        destroy(tail)

    # Update segment grid positions
    for i, seg in enumerate(snake_segments):
        seg.x = old_positions[i][0] if i < len(old_positions) else seg.x
        seg.z = old_positions[i][1] if i < len(old_positions) else seg.z

    # Recalculate all positions properly
    # Head is at (new_x, new_z)
    # Each subsequent segment takes the position of the previous one
    positions = [(new_x, new_z)]
    for i in range(1, len(snake_segments)):
        prev = positions[i - 1]
        positions.append(prev)

    # Actually let's just track positions directly
    # Reset and redo properly
    pass

    if ate:
        spawn_food()


# Let me rewrite the movement logic more cleanly with a position-based approach

snake_positions = []  # list of (gx, gz), head is index 0


def init_game():
    global snake_segments, snake_positions, snake_direction, next_direction
    global score, game_over, current_speed, move_timer
    global food_entity, food_position

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_positions = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        snake_positions.append((gx, gz))
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        seg.x = gx
        seg.z = gz
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def spawn_food():
    global food_entity, food_position
    occupied = set(snake_positions)
    free_cells = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free_cells.append((gx, gz))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader,
        collider='box'
    )


def move_snake():
    global snake_direction, score, current_speed

    head_x, head_z = snake_positions[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    # Wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    # Self collision
    if (new_x, new_z) in snake_positions:
        end_game()
        return

    # Check food
    ate = (food_position is not None and new_x == food_position[0] and new_z == food_position[1])

    # Update positions
    snake_positions.insert(0, (new_x, new_z))

    if not ate:
        snake_positions.pop()
    else:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)

    # Rebuild visual segments
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    for i, (gx, gz) in enumerate(snake_positions):
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        seg.x = gx
        seg.z = gz
        snake_segments.append(seg)

    if ate:
        spawn_food()


def update():
    global snake_direction, next_direction, game_over, current_speed, move_timer

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        snake_direction = next_direction
        move_snake()


init_game()
app.run()
