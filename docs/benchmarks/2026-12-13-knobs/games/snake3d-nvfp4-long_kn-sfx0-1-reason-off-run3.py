from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

for i in range(4):
    if i == 0:
        pos = (0, wall_height / 2, half + wall_thickness / 2)
        sc = (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)
    elif i == 1:
        pos = (0, wall_height / 2, -half - wall_thickness / 2)
        sc = (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)
    elif i == 2:
        pos = (half + wall_thickness / 2, wall_height / 2, 0)
        sc = (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)
    else:
        pos = (-half - wall_thickness / 2, wall_height / 2, 0)
        sc = (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)
    Entity(
        model='cube',
        position=pos,
        scale=sc,
        color=wall_color,
        shader=lit_with_shadows_shader
    )

grid_line_color = color.rgb(50, 140, 50)
for i in range(GRID_SIZE + 1):
    offset = -half + i * CELL_SIZE
    Entity(
        model='cube',
        position=(offset, 0.01, 0),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        color=grid_line_color
    )
    Entity(
        model='cube',
        position=(0, 0.01, offset),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        color=grid_line_color
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

speed_text = Text(
    text='Speed: 5.0',
    position=(-0.85, 0.38),
    scale=1.2,
    color=color.yellow,
    background=True
)

game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0),
    scale=2,
    color=color.red,
    origin=(0, 0),
    background=True,
    enabled=False
)

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def create_snake_segment(gx, gy, is_head=False):
    col = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
    sc = 0.9 if is_head else 0.85
    ent = Entity(
        model='cube',
        position=grid_to_world(gx, gy),
        scale=(sc, sc, sc),
        color=col,
        shader=lit_with_shadows_shader
    )
    return ent


def create_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_segments)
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
            position=grid_to_world(fx, fy),
            scale=(0.8, 0.8, 0.8),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        food.grid_pos = (fx, fy)


def init_game():
    global snake_segments, snake_direction, next_direction, food
    global score, game_over, move_timer, current_speed, game_over_text
    global speed_text

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_y))

    for i, (gx, gy) in enumerate(snake_segments):
        create_snake_segment(gx, gy, is_head=(i == 0))

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED
    game_over_text.enabled = False

    score_text.text = 'Score: 0'
    speed_text.text = f'Speed: {current_speed:.1f}'

    create_food()


def update_snake_visuals():
    for i, seg in enumerate(snake_segments):
        if i < len(snake_segments):
            snake_segments[i] = seg
    for i, ent in enumerate(snake_segments):
        pass
    for i, (gx, gy) in enumerate(snake_segments):
        if i < len(snake_segments):
            pass
    # Rebuild visuals
    for ent in list(scene()):
        if ent.tag == 'snake_seg':
            destroy(ent)

    for i, (gx, gy) in enumerate(snake_segments):
        is_head = (i == 0)
        col = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
        sc = 0.9 if is_head else 0.85
        ent = Entity(
            model='cube',
            position=grid_to_world(gx, gy),
            scale=(sc, sc, sc),
            color=col,
            shader=lit_with_shadows_shader,
            tag='snake_seg'
        )


def move_snake():
    global snake_direction, next_direction, score, game_over
    global current_speed, move_timer, game_over_text, speed_text

    snake_direction = next_direction

    head_x, head_y = snake_segments[0]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    # Wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        game_over = True
        game_over_text.enabled = True
        return

    # Self collision
    if (new_x, new_y) in snake_segments:
        game_over = True
        game_over_text.enabled = True
        return

    # Move snake
    snake_segments.insert(0, (new_x, new_y))

    # Check food
    ate = False
    if food and (new_x, new_y) == (food.grid_pos.x, food.grid_pos.y):
        score += 1
        ate = True
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.1f}'
        create_food()

    if not ate:
        snake_segments.pop()

    # Update visuals
    for ent in list(scene()):
        if hasattr(ent, 'tag') and ent.tag == 'snake_seg':
            destroy(ent)

    for i, (gx, gy) in enumerate(snake_segments):
        is_head = (i == 0)
        col = color.rgb(0, 220, 0) if is_head else color.rgb(0, 160, 0)
        sc = 0.9 if is_head else 0.85
        Entity(
            model='cube',
            position=grid_to_world(gx, gy),
            scale=(sc, sc, sc),
            color=col,
            shader=lit_with_shadows_shader,
            tag='snake_seg'
        )


def input(key):
    global next_direction, game_over, game_over_text

    if key == 'r':
        init_game()
        return

    if game_over:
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
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0
        move_snake()

    # Rotate food for visual flair
    if food and not game_over:
        food.rotation_y += 90 * time.dt
        food.y = 0.5 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
