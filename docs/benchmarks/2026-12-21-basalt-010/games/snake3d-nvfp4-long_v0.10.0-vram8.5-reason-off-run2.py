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

camera.position = (0, 22, -18)
camera.rotation_x = 55
camera.rotation_y = 0
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.3))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(30, 60, 40),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.color(0, 0, 70)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.color(0, 0, 70)
    )

wall_color = color.color(200, 70, 50)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = None
score = 0
game_over = False
move_speed = INITIAL_SPEED
move_timer = 0.0
move_interval = 1.0 / move_speed


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_segments = []
    snake_direction = (0, 1)
    next_direction = (0, 1)

    for i in range(3):
        gx = start_x
        gy = start_y - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gy),
            color=color.color(120, 80, 50) if i == 0 else color.color(120, 70, 40 + i * 5),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, gy)})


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
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global score, game_over, move_speed, move_interval, move_timer
    global snake_direction, next_direction

    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)

    score = 0
    game_over = False
    move_speed = INITIAL_SPEED
    move_interval = 1.0 / move_speed
    move_timer = 0.0

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def update_snake():
    global snake_direction, next_direction, score, move_speed, move_interval

    snake_direction = next_direction

    head = snake_segments[0]
    hx, hy = head['grid']
    dx, dy = snake_direction
    new_x = hx + dx
    new_y = hy + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    new_grid = (new_x, new_y)
    for seg in snake_segments:
        if seg['grid'] == new_grid:
            end_game()
            return

    ate = (new_grid == food_position)

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(new_x, new_y),
        color=color.color(120, 70, 40),
        shader=lit_with_shadows_shader
    )

    snake_segments.insert(0, {'entity': new_seg, 'grid': new_grid})

    if not ate:
        old_seg = snake_segments.pop()
        destroy(old_seg['entity'])
    else:
        score += 1
        score_text.text = f'Score: {score}'
        move_speed = min(move_speed + SPEED_INCREMENT, MAX_SPEED)
        move_interval = 1.0 / move_speed
        spawn_food()

    for i, seg in enumerate(snake_segments):
        seg['entity'].position = grid_to_world(*seg['grid'])
        if i == 0:
            seg['entity'].color = color.color(120, 80, 55)
        else:
            brightness = max(20, 45 - i * 2)
            seg['entity'].color = color.color(120, 70, brightness)


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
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


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time * 3))


create_snake()
spawn_food()

app.run()
