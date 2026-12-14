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

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(80, 50, 30),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_line_color = color.rgb(60, 100, 60)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=grid_line_color, unlit=True)

wall_color = color.rgb(100, 70, 40)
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.2,
                  color=color.gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.05), scale=1.5,
                    color=color.orange, origin=(0.5, 0.5), enabled=False)

snake_color = color.rgb(30, 180, 80)
head_color = color.rgb(20, 140, 60)
food_color = color.rgb(220, 50, 50)

snake_body = []
snake_entities = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return wx, 0.4, wz


def spawn_food():
    global food_entity
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        return
    pos = random.choice(free)
    wx, wy, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=(wx, wy, wz),
        color=food_color,
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def init_game():
    global snake_body, snake_entities, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    snake_body = []
    snake_entities = []
    occupied = set()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gz = start_z - i
        gx = start_x
        snake_body.append((gx, gz))
        occupied.add((gx, gz))
        wx, wy, wz = grid_to_world(gx, gz)
        c = head_color if i == 0 else snake_color
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                   position=(wx, wy, wz), color=c,
                   shader=lit_with_shadows_shader)
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def update_speed_text():
    mult = current_speed / BASE_SPEED
    speed_text.text = f'Speed: {mult:.1f}x'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global direction, next_direction, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0
    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    snake_body.append((new_x, new_z))
    occupied.add((new_x, new_z))

    wx, wy, wz = grid_to_world(new_x, new_z)
    new_seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                     position=(wx, wy, wz), color=snake_color,
                     shader=lit_with_shadows_shader)
    snake_entities.append(new_seg)

    if len(snake_entities) > 1:
        snake_entities[-2].color = snake_color
    snake_entities[-1].color = head_color

    ate = False
    if food_entity and new_x == int((food_entity.x / CELL_SIZE) + GRID_SIZE // 2 - 0.5) and \
       new_z == int((food_entity.z / CELL_SIZE) + GRID_SIZE // 2 - 0.5):
        ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        update_speed_text()
        spawn_food()
    else:
        old_x, old_z = snake_body.pop(0)
        occupied.discard((old_x, old_z))
        if snake_entities:
            destroy(snake_entities.pop(0))

    if food_entity:
        food_entity.rotation_y += 90 * time.dt * current_speed
        food_entity.y = 0.4 + 0.1 * sin(time.time() * 3)


init_game()
app.run()
