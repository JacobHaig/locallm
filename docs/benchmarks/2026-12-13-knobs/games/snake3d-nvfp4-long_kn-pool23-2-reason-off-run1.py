from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_STEP = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane', scale=(GRID * CELL, 1, GRID * CELL),
    position=(0, -0.01, 0), color=color.hex('#2d5a27'),
    texture='white_cube', texture_scale=(GRID, GRID),
    collider='box'
)

grid_lines = Entity(parent=floor)
for i in range(GRID + 1):
    pos = -GRID * CELL / 2 + i * CELL
    Entity(model='plane', scale=(GRID * CELL, 1, 0.02), position=(0, 0.01, pos),
           color=color.hex('#3a7a33'), parent=grid_lines)
    Entity(model='plane', scale=(0.02, 1, GRID * CELL), position=(pos, 0.01, 0),
           color=color.hex('#3a7a33'), parent=grid_lines)

wall_mat = color.hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, half + wall_t / 2), color=wall_mat, collider='box')
Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, -half - wall_t / 2), color=wall_mat, collider='box')
Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
       position=(half + wall_t / 2, wall_h / 2, 0), color=wall_mat, collider='box')
Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
       position=(-half - wall_t / 2, wall_h / 2, 0), color=wall_mat, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = SPEED_START
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID / 2 + 0.5) * CELL
    z = (gz - GRID / 2 + 0.5) * CELL
    return (x, 0.25, z)


def create_snake():
    global snake_body, snake_entities, direction, pending_direction, occupied
    snake_body = []
    snake_entities = []
    occupied = set()
    start_x = GRID // 2
    start_z = GRID // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        occupied.add((gx, start_z))
        e = Entity(
            model='cube', scale=(CELL * 0.9, CELL * 0.5, CELL * 0.9),
            position=grid_to_world(gx, start_z),
            color=color.hex('#00cc44') if i > 0 else color.hex('#00ff55'),
            y_offset=0
        )
        snake_entities.append(e)
    direction = (1, 0)
    pending_direction = (1, 0)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    free = []
    for x in range(GRID):
        for z in range(GRID):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    food_entity = Entity(
        model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
        position=grid_to_world(*pos),
        color=color.red, y_offset=0
    )
    food_entity.y = 0.35


def add_snake_segment():
    tail = snake_body[-1]
    new_seg = Entity(
        model='cube', scale=(CELL * 0.9, CELL * 0.5, CELL * 0.9),
        position=grid_to_world(*tail),
        color=color.hex('#00cc44'), y_offset=0
    )
    snake_entities.append(new_seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global score, game_over, current_speed, move_timer
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    create_snake()
    spawn_food()


def input(key):
    global direction, pending_direction
    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)


def update(input):
    global direction, pending_direction, score, game_over, move_timer, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0.0

    direction = pending_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID or new_z < 0 or new_z >= GRID:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity:
        fx = int((food_entity.position.x / CELL) + GRID / 2 - 0.5)
        fz = int((food_entity.position.z / CELL) + GRID / 2 - 0.5)
        if (new_x, new_z) == (fx, fz):
            ate = True

    if not ate:
        old_tail = snake_body[-1]
        occupied.discard(old_tail)
        snake_body.pop()
        if snake_entities:
            destroyed = snake_entities.pop()
            destroy(destroyed)

    snake_body.insert(0, (new_x, new_z))
    occupied.add((new_x, new_z))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        add_snake_segment()
        spawn_food()
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_STEP)

    for i, (gx, gz) in enumerate(snake_body):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(gx, gz)

    if food_entity:
        food_entity.y = 0.35 + sin(time.time() * 4) * 0.1
        food_entity.rotation_y += 90 * time.dt


create_snake()
spawn_food()

app.run()
