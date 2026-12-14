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
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    h = Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos), color=color.rgb(50, 120, 50)
    )
    v = Entity(
        model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                      color=color.red, font='Consolas')
restart_text = Text(text='', position=(0, -0.1), origin=(0, 0), scale=1.8,
                    color=color.yellow, font='Consolas')

snake_body = []
snake_head = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
move_interval = 1.0 / INITIAL_SPEED
current_speed = INITIAL_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    c = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free = []
    occupied = set(snake_cells)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, snake_cells, direction, next_direction, score
    global game_over, move_interval, current_speed, food_entity, snake_head

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    snake_cells = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_cells.append((gx, start_z))
        e = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_body.append(e)

    snake_head = snake_body[0]
    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_food_animation():
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + 0.15 * abs(sin(time.time * 3))


def update():
    global direction, next_direction, score, game_over
    global move_timer, move_interval, current_speed

    if game_over:
        return

    update_food_animation()

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0.0

    direction = next_direction

    head_x, head_z = snake_cells[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_cells:
        end_game()
        return

    snake_cells.insert(0, (new_x, new_z))
    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_body.insert(0, new_seg)

    if len(snake_body) > 1:
        old_head = snake_body[1]
        old_head.color = color.rgb(0, 160, 0)
    snake_head = snake_body[0]

    if (new_x, new_z) == food_entity.food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        move_interval = 1.0 / current_speed
        spawn_food()
    else:
        old = snake_body.pop()
        snake_cells.pop()
        destroy(old)


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
