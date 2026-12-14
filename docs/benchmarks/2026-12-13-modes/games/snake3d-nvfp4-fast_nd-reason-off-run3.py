from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
speed = INITIAL_SPEED
move_timer = 0.0
game_over = False
snake_started = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake():
    global snake_segments, snake_body, direction, next_direction, score, speed, game_over, snake_started
    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    snake_body.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    speed = INITIAL_SPEED
    game_over = False
    snake_started = False

    for i in range(3):
        gx = start_x
        gz = start_z - i
        pos = grid_to_world(gx, gz)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=pos,
            color=color.rgb(0, 180, 0) if i == 0 else color.rgb(0, 150, 0),
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        snake_segments.append(seg)
        snake_body.append((gx, gz))

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

    occupied = set(snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    fx, fz = random.choice(free_cells)
    pos = grid_to_world(fx, fz)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(pos[0], 0.5, pos[2]),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader,
        cast_shadows=True
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, next_direction, score, speed, move_timer, game_over, snake_started

    if game_over:
        return

    if not snake_started:
        if held_keys['up arrow'] or held_keys['w'] or held_keys['down arrow'] or held_keys['s'] \
                or held_keys['left arrow'] or held_keys['a'] or held_keys['right arrow'] or held_keys['d']:
            snake_started = True
        else:
            return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return
    move_timer = 0.0

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))
    pos = grid_to_world(new_x, new_z)

    head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=pos,
        color=color.rgb(0, 220, 0),
        shader=lit_with_shadows_shader,
        cast_shadows=True
    )
    snake_segments.append(head)

    if food_entity and new_x == int((food_entity.x / CELL_SIZE) + GRID_SIZE // 2 - 0.5) and \
            new_z == int((food_entity.z / CELL_SIZE) + GRID_SIZE // 2 - 0.5):
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        spawn_food()
    else:
        old_seg = snake_segments.pop(0)
        destroy(old_seg)
        snake_body.pop(0)

    for i, seg in enumerate(snake_segments):
        if i == len(snake_segments) - 1:
            seg.color = color.rgb(0, 220, 0)
        else:
            t = i / max(len(snake_segments) - 1, 1)
            g = int(120 + 80 * t)
            seg.color = color.rgb(0, g, 0)


def input(key):
    global direction, next_direction, game_over, snake_started

    if key == 'r':
        create_snake()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
            snake_started = True
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
            snake_started = True
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
            snake_started = True
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)
            snake_started = True


def update():
    global direction, next_direction, score, speed, move_timer, game_over, snake_started

    if game_over:
        if held_keys['r']:
            create_snake()
        return

    if not snake_started:
        return

    direction = next_direction

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return
    move_timer = 0.0

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))
    pos = grid_to_world(new_x, new_z)

    head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=pos,
        color=color.rgb(0, 220, 0),
        shader=lit_with_shadows_shader,
        cast_shadows=True
    )
    snake_segments.append(head)

    if food_entity:
        food_gx = int(round((food_entity.x / CELL_SIZE) + GRID_SIZE // 2 - 0.5))
        food_gz = int(round((food_entity.z / CELL_SIZE) + GRID_SIZE // 2 - 0.5))
        if new_x == food_gx and new_z == food_gz:
            score += 1
            score_text.text = f'Score: {score}'
            speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
            spawn_food()
        else:
            old_seg = snake_segments.pop(0)
            destroy(old_seg)
            snake_body.pop(0)
    else:
        old_seg = snake_segments.pop(0)
        destroy(old_seg)
        snake_body.pop(0)

    for i, seg in enumerate(snake_segments):
        if i == len(snake_segments) - 1:
            seg.color = color.rgb(0, 220, 0)
        else:
            t = i / max(len(snake_segments) - 1, 1)
            g = int(120 + 80 * t)
            seg.color = color.rgb(0, g, 0)


create_snake()
app.run()
