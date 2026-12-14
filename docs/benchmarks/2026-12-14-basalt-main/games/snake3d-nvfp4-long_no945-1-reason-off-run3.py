from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(55, 30, 0))
AmbientLight(color=color.rgb(100, 100, 120), intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0, pos),
        color=color.rgb(50, 120, 50),
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.3), position=(0, wall_height / 2, half + 0.15), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.3), position=(0, wall_height / 2, -half - 0.15), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.5), position=(half + 0.15, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.5), position=(-half - 0.15, wall_height / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5, color=color.yellow, origin=(1, 0))

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def spawn_food():
    global food
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        if food:
            food.position = grid_to_world(pos[0], pos[1])
            food.grid_x = pos[0]
            food.grid_z = pos[1]
        else:
            food = Entity(
                model='cube',
                scale=(0.7, 0.7, 0.7),
                position=grid_to_world(pos[0], pos[1]),
                color=color.red,
                rotation=(0, 45, 0)
            )
            food.grid_x = pos[0]
            food.grid_z = pos[1]


def add_segment():
    last = snake_segments[-1]
    new_seg = Entity(
        model='cube',
        scale=(0.85, 0.85, 0.85),
        position=grid_to_world(last.grid_x, last.grid_z),
        color=color.rgb(0, 180, 0)
    )
    new_seg.grid_x = last.grid_x
    new_seg.grid_z = last.grid_z
    snake_segments.append(new_seg)


def init_game():
    global snake_segments, direction, next_direction, food, score
    global game_over, move_timer, current_speed, game_over_text

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    game_over_text.enabled = False

    head = Entity(
        model='cube',
        scale=(0.9, 0.9, 0.9),
        position=grid_to_world(start_x, start_z),
        color=color.rgb(0, 255, 80)
    )
    head.grid_x = start_x
    head.grid_z = start_z
    snake_segments.append(head)

    for i in range(3):
        add_segment()

    spawn_food()
    update_score()


def update_score():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.3f}s'


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    for s in snake_segments:
        if s.grid_x == gx and s.grid_z == gz:
            return True
    return False


def game_over_func():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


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


def update(input):
    global direction, next_direction, move_timer, current_speed, score, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        direction = next_direction

        head = snake_segments[0]
        new_gx = head.grid_x + direction[0]
        new_gz = head.grid_z + direction[1]

        if check_collision(new_gx, new_gz):
            game_over_func()
            return

        ate = False
        if food and new_gx == food.grid_x and new_gz == food.grid_z:
            ate = True

        for i in range(len(snake_segments) - 1, 0, -1):
            prev = snake_segments[i - 1]
            snake_segments[i].grid_x = prev.grid_x
            snake_segments[i].grid_z = prev.grid_z
            snake_segments[i].position = grid_to_world(prev.grid_x, prev.grid_z)

        head.grid_x = new_gx
        head.grid_z = new_gz
        head.position = grid_to_world(new_gx, new_gz)

        if ate:
            score += 1
            add_segment()
            spawn_food()
            current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
            update_score()


init_game()
app.run()
