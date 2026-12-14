from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
Direction = Vec3

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(80, 80, 80)

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                     position=(0, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2),
                     color=wall_color, shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                     position=(0, wall_height / 2, -GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2),
                     color=wall_color, shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                     position=(GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2, 0),
                     color=wall_color, shader=lit_with_shadows_shader))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                     position=(-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2, 0),
                     color=wall_color, shader=lit_with_shadows_shader))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    grid_lines.append(Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                             position=(pos, 0.01, 0), color=color.rgb(50, 100, 50)))
    grid_lines.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                             position=(0, 0.01, pos), color=color.rgb(50, 100, 50)))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = Direction.right
snake_grow = False
food = None
score = 0
game_over = False
current_speed = INITIAL_SPEED
move_timer = 0.0
move_interval = 1.0 / INITIAL_SPEED

def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)

def create_snake_segment(gx, gy, is_head=False):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=color.lime if is_head else color.green,
        shader=lit_with_shadows_shader
    )
    return seg

def spawn_food():
    global food
    occupied = set((s.x, s.z) for s in snake_grid_positions)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if free_cells:
        fx, fy = random.choice(free_cells)
        if food:
            destroy(food)
        food = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=grid_to_world(fx, fy),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        food.grid_pos = (fx, fy)

snake_grid_positions = []

def init_game():
    global snake_segments, snake_direction, snake_grow, food, score, game_over
    global current_speed, move_timer, move_interval, snake_grid_positions

    for seg in snake_segments:
        destroy(seg)
    if food:
        destroy(food)

    snake_segments = []
    snake_grid_positions = []
    snake_direction = Direction.right
    snake_grow = False
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_timer = 0.0
    move_interval = 1.0 / INITIAL_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_grid_positions.append((gx, start_y))
        seg = create_snake_segment(gx, start_y, is_head=(i == 0))
        seg.grid_pos = (gx, start_y)
        snake_segments.append(seg)

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()

def input(key):
    global snake_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction.down:
            snake_direction = Direction.up
    elif key in ('down arrow', 's'):
        if snake_direction != Direction.up:
            snake_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction.right:
            snake_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction.left:
            snake_direction = Direction.right

def update(input):
    global snake_direction, snake_grow, food, score, game_over
    global current_speed, move_timer, move_interval, snake_grid_positions

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0.0

    head = snake_grid_positions[0]
    new_x = head[0]
    new_y = head[1]

    if snake_direction == Direction.up:
        new_y += 1
    elif snake_direction == Direction.down:
        new_y -= 1
    elif snake_direction == Direction.left:
        new_x -= 1
    elif snake_direction == Direction.right:
        new_x += 1

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        trigger_game_over()
        return

    if (new_x, new_y) in snake_grid_positions:
        trigger_game_over()
        return

    snake_grid_positions.insert(0, (new_x, new_y))

    new_head = create_snake_segment(new_x, new_y, is_head=True)
    new_head.grid_pos = (new_x, new_y)
    snake_segments.insert(0, new_head)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.green

    if food and (new_x, new_y) == food.grid_pos:
        score += 1
        score_text.text = f'Score: {score}'
        snake_grow = True
        spawn_food()

        current_speed = min(INITIAL_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        move_interval = 1.0 / current_speed
    else:
        if not snake_grow:
            removed = snake_grid_positions.pop()
            if snake_segments:
                destroy(snake_segments.pop())
        snake_grow = False

def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True

init_game()

app.run()
