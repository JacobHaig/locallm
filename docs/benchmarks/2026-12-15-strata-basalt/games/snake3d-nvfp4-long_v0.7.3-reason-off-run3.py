from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

Entity.default_shader = lit_with_shadows_shader

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

Direction = Entity()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=color.rgb(100, 60, 30)),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.rgb(100, 60, 30)),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.rgb(100, 60, 30)),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.rgb(100, 60, 30)),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_segments = []
food = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gy, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gy),
            color=color.rgb(0, 200, 0),
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gy),
            color=color.rgb(0, 160, 0),
        )
    return seg


def spawn_food():
    global food
    occupied = set((s.x, s.y) for s in snake_grid)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if free:
        pos = random.choice(free)
        if food:
            destroy(food)
        food = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=grid_to_world(pos[0], pos[1]),
            color=color.red,
        )
        food.grid_pos = pos


def init_game():
    global snake_segments, snake_grid, direction, next_direction, score
    global game_over, move_timer, current_speed, food, game_over_text

    for s in snake_segments:
        destroy(s)
    if food:
        destroy(food)

    snake_segments = []
    snake_grid = []

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_grid.append((gx, start_y))
        snake_segments.append(create_snake_segment(gx, start_y, is_head=(i == 0)))

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def input(key):
    global direction, next_direction, game_over, game_over_text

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


def move_snake():
    global direction, next_direction, score, game_over, current_speed
    global game_over_text, move_timer

    direction = next_direction

    head_x, head_y = snake_grid[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    if (new_x, new_y) in snake_grid:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    ate = False
    if food and (new_x, new_y) == food.grid_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_grid)}'

    snake_grid.insert(0, (new_x, new_y))
    new_seg = create_snake_segment(new_x, new_y, is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.rgb(0, 160, 0)

    if not ate:
        tail = snake_segments.pop()
        snake_grid.pop()
        destroy(tail)
    else:
        spawn_food()


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food and not game_over:
        food.rotation_y += time.dt * 90
        food.y = 0.4 + abs(sin(time.time() * 3)) * 0.2


init_game()
app.run()
