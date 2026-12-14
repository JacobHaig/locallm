from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
BG_COLOR = color.rgb(20, 20, 40)

window.color = BG_COLOR
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Vec3
UP = Vec3(0, 1, 0)

snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_entity = None
food_pos = Vec3(0, 0, 0)
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.2
speed_increase = 0.003
min_speed = 0.06
score_text = None
game_over_text = None
restart_text = None
snake_entities = []
floor_entity = None
wall_entities = []
checkerboard = []


def grid_to_world(gx, gz):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2.0
    return Vec3(gx * CELL_SIZE - offset, 0.5, gz * CELL_SIZE - offset)


def world_to_grid(pos):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2.0
    gx = round((pos.x + offset) / CELL_SIZE)
    gz = round((pos.z + offset) / CELL_SIZE)
    return gx, gz


def create_floor():
    entities = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            c = color.rgb(50, 120, 50) if (x + z) % 2 == 0 else color.rgb(40, 100, 40)
            e = Entity(
                model='cube',
                position=grid_to_world(x, z),
                scale=(CELL_SIZE, 0.1, CELL_SIZE),
                color=c,
                shader=lit_with_shadows_shader,
                y=0.0
            )
            entities.append(e)
    return entities


def create_walls():
    walls = []
    offset = GRID_SIZE * CELL_SIZE / 2.0
    wall_height = 1.5
    wall_thickness = 0.5

    for i in range(-1, GRID_SIZE + 1):
        wx = i * CELL_SIZE - offset + CELL_SIZE / 2.0
        walls.append(Entity(
            model='cube',
            position=(wx, wall_height / 2.0, -offset),
            scale=(CELL_SIZE, wall_height, wall_thickness),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        ))
        walls.append(Entity(
            model='cube',
            position=(wx, wall_height / 2.0, offset),
            scale=(CELL_SIZE, wall_height, wall_thickness),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        ))

    for i in range(GRID_SIZE):
        wz = i * CELL_SIZE - offset + CELL_SIZE / 2.0
        walls.append(Entity(
            model='cube',
            position=(-offset, wall_height / 2.0, wz),
            scale=(wall_thickness, wall_height, CELL_SIZE),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        ))
        walls.append(Entity(
            model='cube',
            position=(offset, wall_height / 2.0, wz),
            scale=(wall_thickness, wall_height, CELL_SIZE),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        ))
    return walls


def create_snake_segment(grid_pos):
    world_pos = grid_to_world(grid_pos[0], grid_pos[1])
    e = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader
    )
    return e


def create_head_segment(grid_pos):
    world_pos = grid_to_world(grid_pos[0], grid_pos[1])
    e = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95),
        color=color.rgb(0, 220, 0),
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity, food_pos
    occupied = set()
    for seg in snake_segments:
        occupied.add((seg[0], seg[1]))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(food_pos[0], food_pos[1]),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, food_entity, snake_entities
    global score_text, game_over_text, restart_text

    snake_segments = [(10, 10), (9, 10), (8, 10)]
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0.0

    for e in snake_entities:
        destroy(e)
    snake_entities = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

    for i, seg in enumerate(snake_segments):
        if i == 0:
            e = create_head_segment(seg)
        else:
            e = create_snake_segment(seg)
        snake_entities.append(e)

    spawn_food()
    update_score_text()


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        anchor='center',
        scale=4,
        color=color.red,
        font='VeraMono-Bold'
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.1),
        anchor='center',
        scale=2,
        color=color.white
    )


def get_current_speed():
    return max(min_speed, base_speed - score * speed_increase)


def move_snake():
    global snake_segments, snake_direction, next_direction, score, food_pos

    snake_direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    if new_head == (food_pos[0], food_pos[1]):
        score += 1
        update_score_text()
        spawn_food()
    else:
        snake_segments.pop()

    for i, e in enumerate(snake_entities):
        if i < len(snake_segments):
            seg = snake_segments[i]
            e.position = grid_to_world(seg[0], seg[1])

    while len(snake_entities) < len(snake_segments):
        idx = len(snake_entities)
        if idx == 0:
            e = create_head_segment(snake_segments[idx])
        else:
            e = create_snake_segment(snake_segments[idx])
        snake_entities.append(e)

    if food_entity:
        food_entity.position = grid_to_world(food_pos[0], food_pos[1])


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    current_speed = get_current_speed()

    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    if food_entity:
        food_entity.rotation.y += time.dt * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 3)) * 0.2


checkerboard_entities = create_floor()
wall_entities = create_walls()
init_game()

app.run()
