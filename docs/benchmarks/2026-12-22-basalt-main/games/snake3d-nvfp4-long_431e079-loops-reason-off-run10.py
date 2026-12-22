from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0), color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=grid_line_color, unlit=True)

wall_color = color.rgb(100, 60, 30)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin='center', enabled=False)

snake_entities = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
move_delay = MOVE_DELAY_START
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    c = color.rgb(0, 200, 0) if not is_head else color.rgb(0, 255, 80)
    e = Entity(
        model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz), color=c,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fz), color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.35


def init_game():
    global snake_body, snake_entities, direction, next_direction, score
    global game_over, move_delay, move_timer, food_entity, paused

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_delay = MOVE_DELAY_START
    move_timer = 0
    paused = False

    for i, (gx, gz) in enumerate(snake_body):
        snake_entities.append(create_snake_segment(gx, gz, is_head=(i == 0)))

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer, move_delay

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_delay:
        return
    move_timer = 0

    direction = next_direction
    head_x, head_z = snake_body[0]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_z)
    if new_pos in snake_body:
        end_game()
        return

    snake_body.insert(0, new_pos)
    ate = (new_pos == (snake_body[1].__add__(snake_body[0]) and None) or False)

    ate = False
    if food_entity:
        fw = food_entity.position
        nw = grid_to_world(new_x, new_z)
        if abs(fw.x - nw[0]) < 0.1 and abs(fw.z - nw[2]) < 0.1:
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, move_delay - SPEED_INCREMENT)
        spawn_food()
    else:
        snake_body.pop()

    for i, e in enumerate(snake_entities):
        gx, gz = snake_body[i]
        e.animate_position(grid_to_world(gx, gz), duration=move_delay * 0.8,
                           curve=curve.linear)
        if i == 0:
            e.color = color.rgb(0, 255, 80)
        else:
            e.color = color.rgb(0, 200, 0)

    while len(snake_entities) < len(snake_body):
        gx, gz = snake_body[len(snake_entities)]
        snake_entities.append(create_snake_segment(gx, gz))

    if food_entity:
        food_entity.y = 0.35 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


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
