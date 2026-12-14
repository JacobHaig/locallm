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
AmbientLight(color=color.gray(0.4))

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader
Entity.default collider = 'box'

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(160, 40, 0.6),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    double_sided=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.color(0, 0, 0.7),
        double_sided=True
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
        position=(0, 0.01, pos),
        color=color.color(0, 0, 0.7),
        double_sided=True
    )

wall_color = color.color(200, 60, 0.5)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=1.8,
                    color=color.orange, origin='center', anchor='center')

snake_segments = []
snake_entities = []
food_entity = None
snake_direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    col = color.lime if is_head else color.color(120, 70, 0.7)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=col
    )
    return e


def spawn_food():
    global food_entity
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz),
        color=color.red
    )
    food_entity.y = 0.35


def init_game():
    global snake_segments, snake_entities, snake_direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    occupied = set()
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z - i
        snake_segments.append((start_x, gz))
        occupied.add((start_x, gz))
        e = create_snake_segment(start_x, gz, is_head=(i == 0))
        snake_entities.append(e)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_food_animation():
    global food_entity
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


def move_snake():
    global snake_segments, snake_entities, snake_direction, next_direction
    global score, game_over, current_speed, occupied

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity:
        fx = int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        fz = int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
        if (new_x, new_z) == (fx, fz):
            ate = True

    old_tail = snake_segments[-1]
    snake_segments.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        occupied.add(old_tail)
        new_seg = create_snake_segment(*old_tail, is_head=False)
        snake_entities.append(new_seg)
        spawn_food()
    else:
        occupied.discard(old_tail)
        destroy(snake_entities[-1])
        snake_entities.pop()

    for i, (gx, gz) in enumerate(snake_segments):
        snake_entities[i].position = grid_to_world(gx, gz)
        if i == 0:
            snake_entities[i].color = color.lime
        else:
            t = i / max(len(snake_segments) - 1, 1)
            snake_entities[i].color = color.lerp(color.lime, color.dark_green, t)


def update():
    global move_timer, game_over

    update_food_animation()

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        move_snake()


init_game()
app.run()
