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
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

def create_material(color, emissive=False):
    mat = standard_shader
    return mat

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=grid_line_color, unlit=True)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.6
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=3, color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='', position=(0, -0.15), origin=(0.5, 0.5),
                    scale=1.8, color=color.yellow, font='Consolas', enabled=False)

snake_body_entities = []
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
pending_directions = []


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                   position=(wx, CELL_SIZE * 0.35, wz),
                   color=color.rgb(0, 200, 50),
                   shader=lit_with_shadows_shader)
    else:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                   position=(wx, CELL_SIZE * 0.3, wz),
                   color=color.rgb(0, 170, 40),
                   shader=lit_with_shadows_shader)
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_cells)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.rgb(220, 40, 40),
                         shader=lit_with_shadows_shader)
    food_entity.food_pos = pos


def init_game():
    global snake_cells, direction, next_direction, score, game_over
    global move_timer, current_speed, snake_body_entities, food_entity, pending_directions

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_cells = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    pending_directions = []
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    for i, (gx, gz) in enumerate(snake_cells):
        e = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_body_entities.append(e)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def update_snake_visuals():
    for i, (gx, gz) in enumerate(snake_cells):
        wx, wz = grid_to_world(gx, gz)
        if i < len(snake_body_entities):
            e = snake_body_entities[i]
            e.position = (wx, e.position.y, wz)


def grow_snake():
    last = snake_cells[-1]
    new_seg = (last[0], last[1])
    snake_cells.append(new_seg)
    e = create_snake_segment(new_seg[0], new_seg[1], is_head=False)
    snake_body_entities.append(e)


def step():
    global direction, score, current_speed, move_timer

    if pending_directions:
        direction = pending_directions.pop(0)

    head = snake_cells[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_cells[1:]:
        end_game()
        return

    snake_cells.insert(0, new_head)

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        ate = True
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    if not ate:
        snake_cells.pop()

    update_snake_visuals()


def input(key):
    global pending_directions

    if game_over:
        if key == 'r':
            init_game()
        return

    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = (0, 1)
    elif key in ('down arrow', 's'):
        new_dir = (0, -1)
    elif key in ('left arrow', 'a'):
        new_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        new_dir = (1, 0)

    if new_dir:
        last_dir = pending_directions[-1] if pending_directions else direction
        if (new_dir[0] + last_dir[0], new_dir[1] + last_dir[1]) != (0, 0):
            if len(pending_directions) < 2:
                pending_directions.append(new_dir)


def update():
    global move_timer
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer -= current_speed
        step()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
