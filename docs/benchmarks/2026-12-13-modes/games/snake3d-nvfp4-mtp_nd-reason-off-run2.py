from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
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

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a32')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
speed = BASE_SPEED
move_timer = 0.0
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    col = color.from_hex('#00cc44') if not is_head else color.from_hex('#00ff55')
    scale = 0.85 if not is_head else 0.9
    e = Entity(
        model='cube',
        scale=(scale, scale, scale),
        position=grid_to_world(gx, gz),
        color=col,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, speed, move_timer, occupied, food_entity

    snake_segments = []
    snake_entities = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        occupied.add((gx, start_z))

    for i, (gx, gz) in enumerate(snake_segments):
        e = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    if food_entity:
        destroy(food_entity)
        food_entity = None
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(dt):
    global direction, next_direction, score, game_over, speed, move_timer

    if game_over:
        return

    move_timer += dt
    interval = 1.0 / speed

    if move_timer >= interval:
        move_timer -= interval

        direction = next_direction
        head_x, head_z = snake_segments[0]
        new_x = head_x + direction[0]
        new_z = head_z + direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            end_game()
            return

        if (new_x, new_z) in occupied:
            end_game()
            return

        snake_segments.insert(0, (new_x, new_z))
        occupied.add((new_x, new_z))

        if food_entity:
            fx = int((food_entity.position.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
            fz = int((food_entity.position.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
            if (new_x, new_z) == (fx, fz):
                score += 1
                score_text.text = f'Score: {score}'
                speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)
                spawn_food()
            else:
                old = snake_segments.pop()
                occupied.discard(old)

        for i, e in enumerate(snake_entities):
            if i < len(snake_segments):
                gx, gz = snake_segments[i]
                e.position = grid_to_world(gx, gz)

        while len(snake_entities) < len(snake_segments):
            gx, gz = snake_segments[len(snake_entities)]
            e = create_snake_segment(gx, gz)
            snake_entities.append(e)

        for i, e in enumerate(snake_entities):
            if i == 0:
                e.color = color.from_hex('#00ff55')
                e.scale = (0.9, 0.9, 0.9)
            else:
                e.color = color.from_hex('#00cc44')
                e.scale = (0.85, 0.85, 0.85)

    if food_entity:
        food_entity.rotation_y += 90 * dt
        food_entity.y = 0.5 + 0.15 * sin(time.real_time * 3)


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (1, 0)


init_game()
app.run()
