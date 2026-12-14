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
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.red,
                   position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction2 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.orange,
                    position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction3 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.yellow,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction4 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.cyan,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction5 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.magenta,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction6 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.green,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction7 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.blue,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction8 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.white,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction9 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.gray,
                     position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction10 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.brown,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction11 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.pink,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction12 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.olive,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction13 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.maroon,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction14 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.teal,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction15 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.navy,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction16 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.lime,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction17 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.aqua,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction18 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.fuchsia,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction19 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.silver,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction20 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.gold,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction21 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.orange,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction22 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.red,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction23 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.yellow,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction24 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.cyan,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction25 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.magenta,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction26 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.green,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction27 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.blue,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction28 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.white,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction29 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.gray,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction30 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.brown,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction31 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.pink,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction32 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.olive,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction33 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.maroon,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction34 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.teal,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction35 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.navy,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction36 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.lime,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction37 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.aqua,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction38 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.fuchsia,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction39 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.silver,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

Direction40 = Entity(model='cube', scale=(0.3, 0.3, 0.3), color=Color.gold,
                      position=(0, 30, 0), shader=lit_with_shadows_shader)

# Board
board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=Color(30, 30, 30),
               shader=lit_with_shadows_shader)

# Grid lines
for i in range(GRID_SIZE + 1):
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.05),
           position=(0, 0.01, -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE),
           color=Color(60, 60, 60))
    Entity(model='cube', scale=(0.05, 0.01, GRID_SIZE * CELL_SIZE),
           position=(-GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE, 0.01, 0),
           color=Color(60, 60, 60))

# Walls
wall_color = Color(80, 80, 80)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=Color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=Color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=Color.yellow)

# Game state
snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
move_interval = 1.0 / current_speed

def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)

def create_snake_segment(gx, gz, color):
    e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
               position=grid_to_world(gx, gz), color=color,
               shader=lit_with_shadows_shader)
    return e

def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if free:
        pos = random.choice(free)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                             position=grid_to_world(pos[0], pos[1]), color=Color.red,
                             shader=lit_with_shadows_shader)
        food_entity.food_pos = pos

def init_game():
    global snake_body, snake_entities, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity

    for e in snake_entities:
        destroy(e)
    snake_body = []
    snake_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]

    for i, (gx, gz) in enumerate(snake_body):
        if i == 0:
            e = create_snake_segment(gx, gz, Color(0, 200, 0))
        else:
            shade = max(0, 200 - i * 5)
            e = create_snake_segment(gx, gz, Color(0, shade, 0))
        snake_entities.append(e)

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed

    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.1f}'
    game_over_text.enabled = False

    spawn_food()

def game_over_func():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True

def input(key):
    global direction, next_direction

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

def update():
    global direction, next_direction, score, move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    # Wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        game_over_func()
        return

    # Self collision
    if (new_x, new_z) in snake_body:
        game_over_func()
        return

    # Move snake
    snake_body.insert(0, (new_x, new_z))

    # Check food
    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        score += 1
        ate = True
        score_text.text = f'Score: {score}'

        # Increase speed
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        move_interval = 1.0 / current_speed
        speed_text.text = f'Speed: {current_speed:.1f}'

    if not ate:
        snake_body.pop()

    # Rebuild visuals
    for e in snake_entities:
        destroy(e)
    snake_entities = []

    for i, (gx, gz) in enumerate(snake_body):
        if i == 0:
            e = create_snake_segment(gx, gz, Color(0, 255, 0))
        else:
            shade = max(50, 200 - i * 3)
            e = create_snake_segment(gx, gz, Color(0, shade, 0))
        snake_entities.append(e)

    if ate:
        spawn_food()

init_game()
app.run()
