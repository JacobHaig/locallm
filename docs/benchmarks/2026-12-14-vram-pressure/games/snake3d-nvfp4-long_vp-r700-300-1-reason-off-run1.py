from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#3a7a32'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.from_hex('#3a7a32'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_material = lit_with_shadows_shader
snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
food_pos = None


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake():
    global snake_segments, snake_body, direction, next_direction, score, game_over, current_speed
    global move_timer, food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        snake_body.append((gx, gz))
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.from_hex('#00cc44'),
            shader=snake_material
        )
        snake_segments.append(seg)

    spawn_food()


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_pos),
        color=color.red,
        shader=snake_material
    )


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
    global direction, next_direction, score, game_over, move_timer, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if not ate:
        old = snake_body.pop(0)
        seg = snake_segments.pop(0)
        destroy(seg)

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(new_x, new_z),
        color=color.from_hex('#00cc44'),
        shader=snake_material
    )
    snake_segments.append(new_seg)

    if len(snake_segments) > 1:
        snake_segments[-1].color = color.from_hex('#00ff55')
        for i, seg in enumerate(snake_segments[:-1]):
            t = i / max(len(snake_segments) - 2, 1)
            r = int(0 + t * 0)
            g = int(180 - t * 60)
            b = int(60 + t * 10)
            seg.color = color.rgb(r, g, b)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()


create_snake()
app.run()
