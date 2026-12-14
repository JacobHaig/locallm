from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )
    v = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )

wall_thickness = 0.3
wall_height = 0.8
wall_color = color.rgb(100, 100, 100)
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, anchor='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, anchor='center', visible=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, direction, next_direction, score, game_over, current_speed, move_timer
    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    restart_text.visible = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_y),
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, start_y)})

    spawn_food()


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)

    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.visible = True
    restart_text.visible = True


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            for seg in snake_segments:
                destroy(seg['entity'])
            if food_entity:
                destroy(food_entity)
            create_snake()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (-1, 0)


def update(input):
    global direction, next_direction, move_timer, current_speed, score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_gx = head['grid'][0] + direction[0]
    new_gy = head['grid'][1] + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    new_grid = (new_gx, new_gy)

    for seg in snake_segments:
        if seg['grid'] == new_grid:
            end_game()
            return

    new_head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(new_gx, new_gy),
        color=color.rgb(0, 255, 0),
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, {'entity': new_head, 'grid': new_grid})

    if new_grid == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail['entity'])

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg['entity'].color = color.rgb(0, 255, 0)
        else:
            shade = max(0, 200 - i * 5)
            seg['entity'].color = color.rgb(0, shade, 0)


create_snake()
app.run()
