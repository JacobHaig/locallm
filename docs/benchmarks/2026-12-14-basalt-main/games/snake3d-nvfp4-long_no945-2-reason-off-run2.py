from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(55, 0, 0))

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05, color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.12, GRID_SIZE), position=(pos, 0.01, 0),
           color=color.from_hex('#3a7a32'), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE, 0.12, 0.03), position=(0, 0.01, pos),
           color=color.from_hex('#3a7a32'), parent=grid_lines)

wall_mat = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, -HALF - wall_t / 2), color=wall_mat,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, HALF + wall_t / 2 - CELL_SIZE), color=wall_mat,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE + wall_t * 2),
       position=(-HALF - wall_t / 2, wall_h / 2, 0), color=wall_mat,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE + wall_t * 2),
       position=(HALF + wall_t / 2 - CELL_SIZE, wall_h / 2, 0), color=wall_mat,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=4, color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=2, color=color.orange, enabled=False)

BASE_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

snake_segments = []
snake_entities = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
food_spawned = False


def grid_to_world(gx, gz):
    wx = gx * CELL_SIZE - HALF + CELL_SIZE / 2
    wz = gz * CELL_SIZE - HALF + CELL_SIZE / 2
    return (wx, 0.4, wz)


def create_snake():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, move_timer, current_speed, food_spawned

    snake_segments = []
    for e in snake_entities:
        destroy(e)
    snake_entities = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = (start_x, start_z - i)
        snake_segments.append(seg)
        e = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(*seg),
            color=color.from_hex('#00cc44') if i == 0 else color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        snake_entities.append(e)

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED
    food_spawned = False

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def spawn_food():
    global food_entity, food_spawned
    if food_entity:
        destroy(food_entity)
        food_entity = None

    occupied = set(snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))

    if not free:
        return

    pos = random.choice(free)
    food_entity = Entity(
        model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*pos),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5
    food_spawned = True


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            create_snake()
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
    global direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity

    if game_over:
        return

    move_timer += time.dt
    interval = 1.0 / current_speed

    if move_timer < interval:
        return

    move_timer = 0.0
    direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    nx, nz = new_head
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    ate = False
    if food_entity and new_head == (int(round((food_entity.x + HALF - CELL_SIZE / 2) / CELL_SIZE)),
                                    int(round((food_entity.z + HALF - CELL_SIZE / 2) / CELL_SIZE))):
        ate = True

    if not ate:
        snake_segments.pop()

    while len(snake_entities) < len(snake_segments):
        e = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        snake_entities.append(e)

    for i, seg in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(*seg)
        snake_entities[i].position = (wx, wy, wz)
        if i == 0:
            snake_entities[i].color = color.from_hex('#00ff55')
        else:
            snake_entities[i].color = color.from_hex('#009933')

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {int(current_speed)}'
        spawn_food()


create_snake()
app.run()
