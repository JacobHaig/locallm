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
camera.rotation = (50, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 70, 40)

walls = []
for i in range(GRID_SIZE + 1):
    pos_x = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
           position=(pos_x, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, pos_x), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3, color=color.red, enabled=False)

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, 0.5, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over, speed, move_timer
    global food_entity, food_position

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0
    game_over_text.enabled = False
    score_text.text = 'Score: 0'

    for i in range(3):
        gx = start_x - i
        gz = start_z
        wx, wy, wz = grid_to_world(gx, gz)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, wy, wz),
            color=color.green if i > 0 else color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append((gx, gz, seg))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update(dt):
    global snake_direction, next_direction, score, game_over, speed, move_timer

    if game_over:
        return

    move_timer += dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0

    snake_direction = next_direction

    head_gx, head_gz, head_entity = snake_segments[0]
    new_gx = head_gx + snake_direction[0]
    new_gz = head_gz + snake_direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for i, (gx, gz, _) in enumerate(snake_segments):
        if i == len(snake_segments) - 1:
            break
        if gx == new_gx and gz == new_gz:
            end_game()
            return

    ate = (new_gx == food_position[0] and new_gz == food_position[1])

    for i in range(len(snake_segments) - 1, 0, -1):
        prev_gx, prev_gz, prev_entity = snake_segments[i - 1]
        _, _, cur_entity = snake_segments[i]
        cur_entity.position = prev_entity.position

    head_gx, head_gz, head_entity = snake_segments[0]
    wx, wy, wz = grid_to_world(new_gx, new_gz)
    head_entity.position = (wx, wy, wz)
    snake_segments[0] = (new_gx, new_gz, head_entity)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)

        tail_gx, tail_gz, tail_entity = snake_segments[-1]
        twx, twy, twz = grid_to_world(tail_gx, tail_gz)
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(twx, twy, twz),
            color=color.green,
            shader=lit_with_shadows_shader
        )
        snake_segments.append((tail_gx, tail_gz, new_seg))

        spawn_food()


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
