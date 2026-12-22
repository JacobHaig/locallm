from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Entity(parent=camera, position=(0, 0, 10))

Direction.up = Vec3(0, 1, 0)
Direction.right = Vec3(1, 0, 0)

Direction.right = camera.right_dir
Direction.up = camera.up_dir

Direction.right = Vec3(1, 0, 0)
Direction.up = Vec3(0, 0, 1)

def grid_to_world(x, y):
    wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=grid_line_color
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0, pos),
        color=grid_line_color
    )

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
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
occupied = set()


def spawn_food():
    global food_entity
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    fx, fy = random.choice(free)
    wx, wz = grid_to_world(fx, fy)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fy)


def add_segment(grid_x, grid_y):
    wx, wz = grid_to_world(grid_x, grid_y)
    is_head = len(snake_entities) == 0
    seg_color = color.from_hex('#00cc44') if not is_head else color.from_hex('#00ff55')
    scale = CELL_SIZE * 0.85
    e = Entity(
        model='cube',
        scale=(scale, scale, scale),
        position=(wx, scale / 2, wz),
        color=seg_color,
        shader=lit_with_shadows_shader
    )
    snake_entities.append(e)
    snake_body.append((grid_x, grid_y))
    occupied.add((grid_x, grid_y))


def init_game():
    global snake_segments, snake_entities, food_entity, snake_body
    global direction, next_direction, score, game_over, move_timer, current_speed, occupied

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_entities = []
    snake_body = []
    occupied = set()
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        add_segment(start_x - i, start_y)

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(dt):
    global direction, next_direction, score, game_over, move_timer, current_speed, occupied

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0

    direction = next_direction

    head_x, head_y = snake_body[-1]
    dx, dy = direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in occupied:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_y) == food_entity.food_pos:
        ate = True

    if not ate:
        old_seg = snake_body.pop(0)
        occupied.discard(old_seg)
        old_entity = snake_entities.pop(0)
        destroy(old_entity)

    add_segment(new_x, new_y)

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    for i, e in enumerate(snake_entities):
        if i == len(snake_entities) - 1:
            e.color = color.from_hex('#00ff55')
            e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
        else:
            brightness = 0.4 + 0.4 * (i / max(len(snake_entities) - 1, 1))
            e.color = color(0, brightness, brightness * 0.3)
            e.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
