from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
TICK_START = 0.22
TICK_MIN = 0.07
TICK_DECREASE = 0.004

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.from_hex('#2d5a27'), y=-0.5,
    shader=lit_with_shadows_shader,
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

wall_color = color.from_hex('#5c3a1e')
for i in range(GRID_SIZE):
    Entity(model='cube', scale=(CELL_SIZE, 0.6, 0.15),
           position=(i - GRID_SIZE // 2 + 0.5, 0, -GRID_SIZE // 2),
           color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, 0.6, 0.15),
           position=(i - GRID_SIZE // 2 + 0.5, 0, GRID_SIZE // 2),
           color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.15, 0.6, CELL_SIZE),
           position=(-GRID_SIZE // 2, 0, i - GRID_SIZE // 2 + 0.5),
           color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.15, 0.6, CELL_SIZE),
           position=(GRID_SIZE // 2, 0, i - GRID_SIZE // 2 + 0.5),
           color=wall_color, shader=lit_with_shadows_shader)

camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

snake_entities = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
tick_rate = TICK_START
move_timer = 0.0


def grid_to_world(gx, gy):
    return Vec3(gx - GRID_SIZE // 2 + 0.5, 0, gy - GRID_SIZE // 2 + 0.5)


def occupied_cells():
    return set(snake_body)


def spawn_food():
    global food_entity
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
            if (x, y) not in occupied_cells()]
    if not free:
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=grid_to_world(*pos),
        color=color.red, shader=lit_with_shadows_shader
    )
    food_entity._grid = pos


score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin=(0, 0), anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), anchor='center')


def init_game():
    global snake_body, direction, next_direction, score, game_over
    global tick_rate, move_timer, food_entity, snake_entities

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    cx, cy = GRID_SIZE // 2, GRID_SIZE // 2
    snake_body = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    tick_rate = TICK_START
    move_timer = 0.0

    for gx, gy in snake_body:
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                   position=grid_to_world(gx, gy),
                   color=color.from_hex('#39ff14'),
                   shader=lit_with_shadows_shader)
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


def update(dt):
    global direction, next_direction, score, tick_rate, move_timer

    if game_over:
        return

    move_timer += dt
    if move_timer < tick_rate:
        return
    move_timer = 0.0

    direction = next_direction
    hx, hy = snake_body[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
        end_game()
        return

    if (nx, ny) in set(snake_body[1:]):
        end_game()
        return

    snake_body.insert(0, (nx, ny))

    ate = food_entity and (nx, ny) == food_entity._grid
    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        tick_rate = max(TICK_MIN, TICK_START - score * TICK_DECREASE)
        spawn_food()
    else:
        snake_body.pop()

    while len(snake_entities) < len(snake_body):
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                   position=(0, -10, 0),
                   color=color.from_hex('#39ff14'),
                   shader=lit_with_shadows_shader)
        snake_entities.append(e)

    for i, (gx, gy) in enumerate(snake_body):
        snake_entities[i].position = grid_to_world(gx, gy)
        if i == 0:
            snake_entities[i].color = color.from_hex('#00e600')
        else:
            shade = max(0.3, 1.0 - i * 0.02)
            snake_entities[i].color = color.from_hex('#39ff14') * shade


def input(key):
    global direction, next_direction

    if game_over:
        if key == 'r':
            init_game()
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


init_game()
app.run()
