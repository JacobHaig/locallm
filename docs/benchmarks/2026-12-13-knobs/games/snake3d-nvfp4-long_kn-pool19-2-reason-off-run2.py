from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
       y=-0.05, color=color.rgb(34, 120, 34), shader=lit_with_shadows_shader)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 140, 50))
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0.01, pos), color=color.rgb(50, 140, 50))

for x in range(-1, GRID_SIZE + 1):
    for z in [-1, GRID_SIZE]:
        pos = (x - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='cube', scale=(CELL_SIZE, 0.8, CELL_SIZE * 0.3),
               position=(pos, 0.4, (z - GRID_SIZE / 2) * CELL_SIZE),
               color=color.rgb(100, 60, 30), shader=lit_with_shadows_shader)
for z in range(-1, GRID_SIZE + 1):
    for x in [-1, GRID_SIZE]:
        pos = (x - GRID_SIZE / 2) * CELL_SIZE
        Entity(model='cube', scale=(CELL_SIZE * 0.3, 0.8, CELL_SIZE),
               position=(pos, 0.4, (z - GRID_SIZE / 2) * CELL_SIZE),
               color=color.rgb(100, 60, 30), shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.4), scale=2, color=color.orange,
                    origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1
occupied = set()


def grid_to_world(gx, gz):
    return ((gx - GRID_SIZE / 2) * CELL_SIZE, 0.5, (gz - GRID_SIZE / 2) * CELL_SIZE)


def spawn_food():
    global food_entity, occupied
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                         position=grid_to_world(fx, fz), color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.y = 0.5


def init_game():
    global snake_segments, snake_entities, direction, next_direction, score
    global game_over, move_timer, current_speed, speed_level, occupied, food_entity

    for e in snake_entities:
        destroy(e)
    snake_segments = []
    snake_entities = []
    occupied = set()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = (start_x, start_z - i)
        snake_segments.append(seg)
        occupied.add(seg)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=grid_to_world(*seg), color=color.rgb(0, 200, 0),
                   shader=lit_with_shadows_shader)
        snake_entities.append(e)

    snake_entities[0].color = color.rgb(0, 255, 80)

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def move_snake():
    global direction, next_direction, score, current_speed, speed_level, occupied

    direction = next_direction
    head = snake_segments[-1]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in occupied:
        end_game()
        return

    snake_segments.append(new_head)
    occupied.add(new_head)

    ate = False
    if food_entity and new_head == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2),
                                     int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2)):
        ate = True

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        speed_level = score // 50 + 1
        current_speed = max(MIN_SPEED, BASE_SPEED - (speed_level - 1) * SPEED_INCREMENT)
        speed_text.text = f'Speed: {speed_level}'
        spawn_food()
    else:
        old_seg = snake_segments.pop(0)
        occupied.discard(old_seg)

    for i, e in enumerate(snake_entities):
        e.position = grid_to_world(*snake_segments[i])

    if ate:
        new_e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=grid_to_world(*snake_segments[-1]), color=color.rgb(0, 200, 0),
                       shader=lit_with_shadows_shader)
        snake_entities.append(new_e)

    for i, e in enumerate(snake_entities):
        if i == len(snake_entities) - 1:
            e.color = color.rgb(0, 255, 80)
        elif i == 0:
            e.color = color.rgb(0, 100, 0)
        else:
            t = i / len(snake_entities)
            g = int(150 + 100 * (1 - t))
            e.color = color.rgb(0, g, 0)


def food_animation():
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.real_time * 3))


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


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    food_animation()


init_game()
app.run()
