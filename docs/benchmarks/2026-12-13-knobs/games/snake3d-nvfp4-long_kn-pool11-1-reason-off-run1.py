from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_DECREASE = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(180, 180, 200, 255))

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
       y=-0.05, color=color.rgb(34, 85, 34), shader=lit_with_shadows_shader)

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.04, 0), color=color.rgb(50, 110, 50))
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.03),
           position=(0, -0.04, pos), color=color.rgb(50, 110, 50))

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            x = (i - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            z = (j - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            Entity(model='cube', scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                   position=(x, 0.01, z), color=color.rgb(40, 100, 40))

wall_color = color.rgb(100, 70, 40)
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, 0.8, 0.3),
       position=(0, 0.4, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, 0.8, 0.3),
       position=(0, 0.4, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, 0.8, GRID_SIZE * CELL_SIZE + 0.5),
       position=(half + 0.15, 0.4, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, 0.8, GRID_SIZE * CELL_SIZE + 0.5),
       position=(-half - 0.15, 0.4, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gold,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.38), scale=2, color=color.orange,
                    origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
speed_level = 1


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.4, z)


def create_snake():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        pos = grid_to_world(gx, gz)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                   position=pos, color=color.rgb(0, 200, 50), shader=lit_with_shadows_shader)
        snake_entities.append(e)

    snake_body = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    pos = grid_to_world(fx, fz)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=pos, color=color.rgb(255, 50, 50), shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def add_segment():
    gx, gz = snake_body[0]
    pos = grid_to_world(gx, gz)
    e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
               position=pos, color=color.rgb(0, 160, 40), shader=lit_with_shadows_shader)
    snake_entities.append(e)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global snake_body, direction, next_direction, score, game_over, move_timer
    global current_speed, speed_level, food_entity

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    speed_level = 1

    game_over_text.enabled = False
    restart_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'

    create_snake()
    spawn_food()


def update_snake():
    global snake_body, direction, next_direction, score, game_over, current_speed, speed_level

    direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    fx, fz = -1, -1
    if food_entity:
        fx = int(round(food_entity.x / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        fz = int(round(food_entity.z / CELL_SIZE + GRID_SIZE // 2 - 0.5))

    ate = (new_x == fx and new_z == fz)

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_DECREASE)
        speed_level = int((SPEED_START - current_speed) / SPEED_DECREASE) + 1
        speed_text.text = f'Speed: {speed_level}'
        add_segment()
        spawn_food()
    else:
        snake_body.pop()

    for i, e in enumerate(snake_entities):
        if i < len(snake_body):
            gx, gz = snake_body[i]
            pos = grid_to_world(gx, gz)
            e.position = pos
            if i == 0:
                e.color = color.rgb(0, 255, 80)
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                t = i / max(len(snake_body) - 1, 1)
                g = int(200 - t * 100)
                e.color = color.rgb(0, g, int(40 + t * 20))
                s = CELL_SIZE * (0.85 - t * 0.15)
                e.scale = (s, s, s)


def input(key):
    global direction, next_direction

    if game_over:
        if key == 'r':
            restart()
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
        update_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + abs(sin(time.time * 3)) * 0.15


create_snake()
spawn_food()

app.run()
