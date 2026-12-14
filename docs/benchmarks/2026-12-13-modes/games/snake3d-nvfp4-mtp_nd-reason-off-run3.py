from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

sky.color = color.rgb(30, 30, 50)

Direction = Entity()
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)

snake_segments = []
snake_body_entities = []
food = None
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas', origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='Consolas')
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False, font='Consolas')

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 0.5, GRID_SIZE * CELL_SIZE),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    line_h = Entity(
        model='cube',
        position=(0, -0.24, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
        color=color.rgb(50, 120, 50)
    )
    line_v = Entity(
        model='cube',
        position=(pos, -0.24, 0),
        scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50)
    )

wall_thickness = 0.5
wall_height = 1.5
half = GRID_SIZE * CELL_SIZE / 2

wall_n = Entity(model='cube', position=(0, wall_height / 2 - 0.5, half + wall_thickness / 2),
                scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader)
wall_s = Entity(model='cube', position=(0, wall_height / 2 - 0.5, -half - wall_thickness / 2),
                scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader)
wall_e = Entity(model='cube', position=(half + wall_thickness / 2, wall_height / 2 - 0.5, 0),
                scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                color=color.rgb(80, 80, 80), shader=lit_with_shadows_shader)
wall_w = Entity(model='cube', position=(-half - wall_thickness / 2, wall_height / 2 - 0.5, 0),
                scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                color=color.rgb(80, 80, 80), shader=lit_with_shadows_shader)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.25, wz)


def spawn_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        cell = random.choice(free_cells)
        if food:
            destroy(food)
        food = Entity(
            model='cube',
            position=grid_to_world(cell[0], cell[1]),
            scale=(0.8, 0.8, 0.8),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        food.grid_pos = cell


def init_game():
    global snake_segments, snake_body_entities, direction, next_direction
    global score, game_over, speed, move_timer, food

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities.clear()
    snake_segments.clear()
    if food:
        destroy(food)
        food = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))

    for i, seg in enumerate(snake_segments):
        head_color = color.rgb(0, 200, 0)
        body_color = color.rgb(0, 150, 50)
        c = head_color if i == 0 else body_color
        e = Entity(
            model='cube',
            position=grid_to_world(seg[0], seg[1]),
            scale=(0.9, 0.9, 0.9),
            color=c,
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)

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
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global direction, next_direction, score, game_over, speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0
    direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    nx, nz = new_head
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    ate = False
    if food and (nx, nz) == (food.grid_pos[0], food.grid_pos[1]):
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)

    if not ate:
        snake_segments.pop()

    while len(snake_body_entities) < len(snake_segments):
        e = Entity(
            model='cube',
            position=(0, -10, 0),
            scale=(0.9, 0.9, 0.9),
            color=color.rgb(0, 150, 50),
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)

    for i, seg in enumerate(snake_segments):
        snake_body_entities[i].position = grid_to_world(seg[0], seg[1])
        if i == 0:
            snake_body_entities[i].color = color.rgb(0, 220, 0)
        else:
            shade = max(80, 180 - i * 5)
            snake_body_entities[i].color = color.rgb(0, shade, 40)

    if ate:
        spawn_food()


init_game()
app.run()
