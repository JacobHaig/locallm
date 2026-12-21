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

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.5)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='quad', scale=(GRID_SIZE * CELL_SIZE, 0.02, 1), position=(0, 0.01, pos),
           color=color.color(180, 0, 0.7), shader=lit_with_shadows_shader, parent=grid_lines)
    Entity(model='quad', scale=(0.02, 1, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0),
           color=color.color(180, 0, 0.7), shader=lit_with_shadows_shader, parent=grid_lines)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.01, 0), color=color.color(120, 60, 0.4),
               shader=lit_with_shadows_shader, texture_scale=(GRID_SIZE, GRID_SIZE))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
wall_color = color.color(200, 80, 0.5)

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      enabled=False, font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')

snake_body = []
snake_entities = []
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
food_position = (0, 0)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, CELL_SIZE / 2, wz)


def create_snake():
    global snake_body, snake_entities, direction, next_direction, score, game_over
    global move_timer, current_speed

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake_body.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        cell = (start_x - i, start_z)
        snake_body.append(cell)
        wx, wy, wz = grid_to_world(cell[0], cell[1])
        shade = 0.0 if i == 0 else min(0.6, i * 0.05)
        c = color.lerp(color.green, color.dark_green, shade) if i > 0 else color.green
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=(wx, wy, wz), color=c, shader=lit_with_shadows_shader)
        snake_entities.append(e)

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    spawn_food()


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    wx, wy, wz = grid_to_world(food_position[0], food_position[1])
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, wy, wz), color=color.red, shader=lit_with_shadows_shader)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        create_snake()
        return

    if game_over:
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


def update(input_dt):
    global direction, next_direction, score, game_over, move_timer, current_speed, food_position

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0
    direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)

    wx, wy, wz = grid_to_world(new_head[0], new_head[1])
    head_entity = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                         position=(wx, wy, wz), color=color.green, shader=lit_with_shadows_shader)
    snake_entities.insert(0, head_entity)

    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.1f}'
        spawn_food()
    else:
        removed = snake_body.pop()
        if snake_entities:
            destroy(snake_entities.pop())

    for i, e in enumerate(snake_entities):
        cell = snake_body[i]
        wx, wy, wz = grid_to_world(cell[0], cell[1])
        e.position = (wx, wy, wz)
        if i == 0:
            e.color = color.green
        else:
            shade = min(0.7, i * 0.03)
            e.color = color.lerp(color.green, color.dark_green, shade)

    if food_entity:
        food_entity.y = CELL_SIZE / 2 + 0.1 * abs(sin(time.time() * 3))
        food_entity.rotation_y += 90 * time.dt


create_snake()
app.run()
