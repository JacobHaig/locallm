from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.5)

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 100, 34),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 130, 50)
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 130, 50)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
grow_pending = 0


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=grid_to_world(start_x, start_y - i),
            color=color.rgb(0, 180, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)


def spawn_food():
    global food_entity
    occupied = set()
    for seg in snake_segments:
        gx = int(round(seg.position.x / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        gy = int(round(seg.position.z / CELL_SIZE + GRID_SIZE // 2 - 0.5))
        occupied.add((gx, gy))

    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if free_cells:
        fx, fy = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=grid_to_world(fx, fy),
            color=color.rgb(220, 40, 40),
            shader=lit_with_shadows_shader
        )
        food_entity.y = 0.5
        food_entity.rotation_y = 45


def get_snake_grid_pos():
    head = snake_segments[0]
    gx = int(round(head.position.x / CELL_SIZE + GRID_SIZE // 2 - 0.5))
    gy = int(round(head.position.z / CELL_SIZE + GRID_SIZE // 2 - 0.5))
    return gx, gy


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.rgb(100, 50, 50)


def restart_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, grow_pending, food_entity

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    grow_pending = 0

    game_over_text.enabled = False
    restart_text.enabled = False
    score_text.text = 'Score: 0'

    create_snake()
    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def move_snake():
    global snake_direction, next_direction, score, current_speed, grow_pending

    snake_direction = next_direction
    dx, dy = snake_direction

    head = snake_segments[0]
    gx, gy = get_snake_grid_pos()
    new_gx = gx + dx
    new_gy = gy + dy

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    new_pos = grid_to_world(new_gx, new_gy)

    for seg in snake_segments:
        if abs(seg.position.x - new_pos[0]) < 0.1 and abs(seg.position.z - new_pos[2]) < 0.1:
            end_game()
            return

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].position = snake_segments[i - 1].position

    snake_segments[0].position = new_pos
    snake_segments[0].color = color.rgb(0, 220, 0)

    if food_entity:
        if abs(snake_segments[0].position.x - food_entity.position.x) < 0.5 and \
           abs(snake_segments[0].position.z - food_entity.position.z) < 0.5:
            score += 1
            score_text.text = f'Score: {score}'
            current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
            grow_pending += 1
            spawn_food()

    if grow_pending > 0:
        grow_pending -= 1
        tail = snake_segments[-1]
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=tail.position,
            color=color.rgb(0, 150, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(new_seg)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


create_snake()
spawn_food()

app.run()
