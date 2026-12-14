from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.15
MOVE_DELAY_MIN = 0.05
SPEED_INCREMENT = 0.002

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = []
wall_color = color.rgb(80, 80, 80)

walls.append(Entity(
    model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
    shader=lit_with_shadows_shader
))
walls.append(Entity(
    model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
    shader=lit_with_shadows_shader
))
walls.append(Entity(
    model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
    shader=lit_with_shadows_shader
))
walls.append(Entity(
    model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
    shader=lit_with_shadows_shader
))

for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 150, 50))
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 150, 50))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=3, color=color.red)
restart_text = Text(text='', position=(0, -0.08), origin=(0, 0), scale=1.5, color=color.yellow)

snake_segments = []
snake_models = []
food = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
move_delay = MOVE_DELAY_START
snake_head_pos = (0, 0)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if free:
        pos = random.choice(free)
        if food:
            food.position = grid_to_world(pos[0], pos[1])
        else:
            food = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                position=grid_to_world(pos[0], pos[1]),
                color=color.red,
                shader=lit_with_shadows_shader
            )
        return pos
    return None


def init_game():
    global snake_segments, snake_models, direction, next_direction, score
    global game_over, move_timer, move_delay, food, snake_head_pos

    for m in snake_models:
        destroy(m)
    snake_models = []
    snake_segments = []

    if food:
        destroy(food)
        food = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        snake_segments.append((start_x - i, start_z))

    snake_head_pos = snake_segments[0]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    move_delay = MOVE_DELAY_START

    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    restart_text.text = ''

    for i, seg in enumerate(snake_segments):
        c = color.lerp(color.green, color.dark_green, i / 3) if i > 0 else color.lime
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(seg[0], seg[1]),
            color=c,
            shader=lit_with_shadows_shader
        )
        snake_models.append(e)

    spawn_food()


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


def update():
    global direction, next_direction, score, game_over, move_timer, move_delay, snake_head_pos

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_delay:
        return

    move_timer = 0
    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    if (new_x, new_z) in snake_segments:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    snake_segments.insert(0, (new_x, new_z))
    snake_head_pos = (new_x, new_z)

    ate = False
    if food and new_x == int((food.position.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5) and \
       new_z == int((food.position.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5):
        ate = True

    if not ate:
        snake_segments.pop()

    while len(snake_models) < len(snake_segments):
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(0, -10, 0),
            color=color.dark_green,
            shader=lit_with_shadows_shader
        )
        snake_models.append(e)

    for i, seg in enumerate(snake_segments):
        snake_models[i].position = grid_to_world(seg[0], seg[1])
        if i == 0:
            snake_models[i].color = color.lime
        else:
            t = i / max(len(snake_segments) - 1, 1)
            snake_models[i].color = color.lerp(color.green, color.dark_green, t)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - score * SPEED_INCREMENT)
        spawn_food()


init_game()
app.run()
