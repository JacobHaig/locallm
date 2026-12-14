from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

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
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4),
       position=(0, wall_height / 2, half + 0.2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4),
       position=(0, wall_height / 2, -half - 0.2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5,
                  color=color.light_gray, origin=(1, 0))

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    col = color.from_hex('#00cc44') if is_head else color.from_hex('#00aa33')
    sc = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        scale=(sc, sc, sc),
        position=(grid_to_world(gx, gz)[0], sc / 2 + 0.05, grid_to_world(gx, gz)[1]),
        color=col,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=(grid_to_world(fx, fz)[0], 0.4, grid_to_world(fx, fz)[1]),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fz)


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    snake_segments = []
    snake_entities = []
    occupied = set()
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    direction = (1, 0)
    next_direction = (1, 0)

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))

    for i, (gx, gz) in enumerate(snake_segments):
        e = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_entities.append(e)

    if food_entity:
        destroy(food_entity)
        food_entity = None

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update_snake():
    global snake_segments, snake_entities, direction, next_direction
    global score, current_speed, occupied

    direction = next_direction
    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'

    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    if not ate:
        tail = snake_segments.pop()
        occupied.discard(tail)

    for i, e in enumerate(snake_entities):
        gx, gz = snake_segments[i]
        e.position = (grid_to_world(gx, gz)[0], e.scale.y / 2 + 0.05,
                      grid_to_world(gx, gz)[1])

    if ate:
        new_seg = create_snake_segment(snake_segments[-1][0], snake_segments[-1][1])
        snake_entities.append(new_seg)
        spawn_food()

    for i, e in enumerate(snake_entities):
        if i == 0:
            e.color = color.from_hex('#00ff55')
        else:
            t = i / max(len(snake_entities) - 1, 1)
            r = int(0 * (1 - t))
            g = int(170 - 70 * t)
            b = int(50 * (1 - t))
            e.color = color.rgb(r, g, b)


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            for e in snake_entities:
                destroy(e)
            snake_entities = []
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
