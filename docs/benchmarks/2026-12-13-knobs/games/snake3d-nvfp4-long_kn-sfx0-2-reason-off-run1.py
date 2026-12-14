from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(180, 180, 200, 255))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(100, 70, 40)
wall_height = 0.6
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white, font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.5), origin='center',
                      scale=3, color=color.red, font='VeraMono.ttf')
restart_text = Text(text='', position=(0, 0.35), origin='center',
                    scale=1.5, color=color.yellow, font='VeraMono.ttf')

snake_entities = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
move_interval = SPEED_START


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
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
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gz),
            color=color.rgb(30, 180, 30),
            shader=lit_with_shadows_shader
        )
    else:
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
            position=grid_to_world(gx, gz),
            color=color.rgb(50, 200, 50),
            shader=lit_with_shadows_shader
        )
    return e


def init_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity
    global snake_entities

    for e in snake_entities:
        if e:
            destroy(e)
    snake_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    next_direction = (0, -1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    move_interval = SPEED_START

    for i, (gx, gz) in enumerate(snake_body):
        e = create_snake_segment(gx, gz, is_head=(i == 0))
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


def update_snake():
    global snake_body, direction, next_direction, score, game_over
    global move_interval, food_entity

    direction = next_direction
    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or \
       new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    if not ate:
        snake_body.pop()

    for i, e in enumerate(snake_entities):
        if e:
            e.position = grid_to_world(snake_body[i][0], snake_body[i][1])

    if ate:
        new_e = create_snake_segment(snake_body[-1][0], snake_body[-1][1])
        snake_entities.append(new_e)
        for i, e in enumerate(snake_entities):
            if e:
                if i == 0:
                    e.color = color.rgb(30, 180, 30)
                    e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
                else:
                    e.color = color.rgb(50, 200, 50)
                    e.scale = (CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75)
        spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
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


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
