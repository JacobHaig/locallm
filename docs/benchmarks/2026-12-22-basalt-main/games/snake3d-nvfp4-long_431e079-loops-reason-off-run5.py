from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.008
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity(parent=camera, ui=True, position=(-0.85, 0.45), text='Score: 0',
                   scale=1.5, color=color.white, origin=(-0.5, 0.5))
GameOverText = Entity(parent=camera, ui=True, position=(0, 0), text='',
                      scale=2, color=color.red, origin='center', enabled=False)
RestartText = Entity(parent=camera, ui=True, position=(0, -0.1), text='Press R to restart',
                     scale=1.2, color=color.orange, origin='center', enabled=False)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 140, 50)
    )
    v_line = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 140, 50)
    )

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2),
           color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2),
           color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0),
           color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0),
           color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader),
]

snake_segments = []
food = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gy, is_head=False):
    col = color.rgb(0, 200, 0) if not is_head else color.rgb(0, 255, 50)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=col,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    return seg


def create_food(gx, gy):
    f = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(gx, gy),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    return f


def spawn_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_positions)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if free_cells:
        fx, fy = random.choice(free_cells)
        if food:
            destroy(food)
        food = create_food(fx, fy)
        food_pos = (fx, fy)


snake_positions = []


def init_game():
    global snake_segments, snake_positions, direction, next_direction, score
    global game_over, move_timer, current_speed, food, food_pos

    for seg in snake_segments:
        destroy(seg)
    if food:
        destroy(food)

    snake_segments = []
    snake_positions = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_positions.append((gx, start_y))
        seg = create_snake_segment(gx, start_y, is_head=(i == 0))
        snake_segments.append(seg)

    Direction.text = 'Score: 0'
    GameOverText.enabled = False
    RestartText.enabled = False

    spawn_food()


def update_direction(new_dir):
    global next_direction
    opposite = (-direction[0], -direction[1])
    if new_dir != opposite:
        next_direction = new_dir


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        update_direction((0, 1))
    elif key in ('down arrow', 's'):
        update_direction((0, -1))
    elif key in ('left arrow', 'a'):
        update_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        update_direction((1, 0))


def game_step():
    global snake_positions, snake_segments, direction, next_direction
    global score, game_over, current_speed, food_pos

    direction = next_direction

    head_x, head_y = snake_positions[0]
    dx, dy = direction
    new_x = head_x + dx
    new_y = head_y + dy

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        game_over = True
        GameOverText.text = 'GAME OVER'
        GameOverText.enabled = True
        RestartText.enabled = True
        return

    # Check self collision
    if (new_x, new_y) in snake_positions:
        game_over = True
        GameOverText.text = 'GAME OVER'
        GameOverText.enabled = True
        RestartText.enabled = True
        return

    # Insert new head
    snake_positions.insert(0, (new_x, new_y))
    new_seg = create_snake_segment(new_x, new_y, is_head=True)
    snake_segments.insert(0, new_seg)

    # Check food
    if (new_x, new_y) == food_pos:
        score += 1
        Direction.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        spawn_food()
    else:
        # Remove tail
        snake_positions.pop()
        tail = snake_segments.pop()
        destroy(tail)

    # Update visuals
    for i, seg in enumerate(snake_segments):
        gx, gy = snake_positions[i]
        seg.position = grid_to_world(gx, gy)
        if i == 0:
            seg.color = color.rgb(0, 255, 50)
            seg.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9)
        else:
            # Gradient from bright to dark green
            ratio = i / max(len(snake_segments) - 1, 1)
            g = int(200 - ratio * 100)
            seg.color = color.rgb(0, g, 0)
            seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.75, CELL_SIZE * 0.85)


def update(dt):
    global move_timer, game_over

    if game_over:
        return

    move_timer += dt
    if move_timer >= current_speed:
        move_timer = 0
        game_step()

    # Rotate food for visual effect
    if food and not game_over:
        food.rotation_y += 90 * dt
        food.rotation_x += 45 * dt


init_game()
app.run()
