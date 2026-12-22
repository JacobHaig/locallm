from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.05
SPEED_INCREMENT = 0.004

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.04, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.04),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=3, color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1),
                    origin='center', scale=1.8, color=color.yellow, enabled=False)

snake_entities = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
move_delay = MOVE_DELAY_START
move_timer = 0.0
game_over = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )


def add_snake_segment(gx, gz, is_head=False):
    global snake_entities
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gz),
            color=color.rgb(0, 160, 50),
            shader=lit_with_shadows_shader
        )
    snake_entities.append(seg)
    return seg


def init_game():
    global snake_body, snake_entities, direction, next_direction
    global score, move_delay, move_timer, game_over, food_entity

    for e in snake_entities:
        destroy(e)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    next_direction = (0, -1)
    score = 0
    move_delay = MOVE_DELAY_START
    move_timer = 0.0
    game_over = False

    for i, (gx, gz) in enumerate(snake_body):
        add_snake_segment(gx, gz, is_head=(i == 0))

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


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
    global direction, next_direction, score, move_delay, move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_delay:
        return

    move_timer = 0.0
    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))
    add_snake_segment(new_x, new_z, is_head=True)

    if len(snake_entities) > 1:
        snake_entities[1].color = color.rgb(0, 200, 0)

    if (new_x, new_z) == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                          int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, move_delay - SPEED_INCREMENT)
        spawn_food()
    else:
        tail = snake_body.pop()
        if snake_entities:
            destroy(snake_entities[-1])
            snake_entities.pop()

    if len(snake_entities) > 1:
        snake_entities[-1].color = color.rgb(0, 160, 50)


init_game()
app.run()
