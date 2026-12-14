from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05, color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(0.04, 0.02, GRID_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.04),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
for x, z, sx, sz in [
    (0, -HALF - 0.25, GRID_SIZE + 1, 0.5),
    (0, HALF + 0.25, GRID_SIZE + 0.5, 0.5),
    (-HALF - 0.25, 0, 0.5, GRID_SIZE + 1),
    (HALF + 0.25, 0, 0.5, GRID_SIZE + 1),
]:
    Entity(model='cube', scale=(sx, wall_h, sz),
           position=(x, wall_h / 2, z), color=wall_color,
           shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=2,
                      color=color.red, origin=(0, 0.5), enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.18
speed = base_speed


def grid_to_world(gx, gz):
    return (gx - HALF + CELL_SIZE / 2, CELL_SIZE / 2, gz - HALF + CELL_SIZE / 2)


def spawn_snake():
    global snake_segments
    snake_segments = []
    start_x, start_z = HALF, HALF
    for i in range(3):
        seg = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=grid_to_world(start_x - i, start_z),
            color=color.rgb(0, 180, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)


def spawn_food():
    global food
    if food:
        destroy(food)
    occupied = set()
    for seg in snake_segments:
        gx = round(seg.position.x + HALF - CELL_SIZE / 2)
        gz = round(seg.position.z + HALF - CELL_SIZE / 2)
        occupied.add((gx, gz))
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    food = Entity(
        model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=grid_to_world(pos[0], pos[1]),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def restart():
    global direction, next_direction, score, game_over, speed, move_timer
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = base_speed
    move_timer = 0.0
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    for seg in snake_segments:
        destroy(seg)
    if food:
        destroy(food)
    spawn_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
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


def update(input_dt):
    global direction, next_direction, score, speed, move_timer

    if game_over:
        return

    move_timer += input_dt
    if move_timer < speed:
        return
    move_timer = 0.0

    direction = next_direction

    head = snake_segments[0]
    gx = round(head.position.x + HALF - CELL_SIZE / 2)
    gz = round(head.position.z + HALF - CELL_SIZE / 2)
    new_gx = gx + direction[0]
    new_gz = gz + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        sx = round(seg.position.x + HALF - CELL_SIZE / 2)
        sz = round(seg.position.z + HALF - CELL_SIZE / 2)
        if sx == new_gx and sz == new_gz:
            end_game()
            return

    new_pos = grid_to_world(new_gx, new_gz)

    ate = False
    if food:
        fx = round(food.position.x + HALF - CELL_SIZE / 2)
        fz = round(food.position.z + HALF - CELL_SIZE / 2)
        if fx == new_gx and fz == new_gz:
            ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        speed = max(0.06, base_speed - score * 0.005)
        new_seg = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=snake_segments[-1].position,
            color=color.rgb(0, 180, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(new_seg)

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].position = snake_segments[i - 1].position

    snake_segments[0].position = new_pos
    snake_segments[0].color = color.rgb(0, 220, 0)

    if ate:
        spawn_food()


spawn_snake()
spawn_food()
app.run()
