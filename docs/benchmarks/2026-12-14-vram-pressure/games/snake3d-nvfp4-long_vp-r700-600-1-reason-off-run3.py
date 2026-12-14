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

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(140, 60, 180),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color),
]

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgba(100, 100, 100, 80), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.rgba(100, 100, 100, 80), parent=grid_lines)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_body_parent = Entity()
food_parent = Entity()


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.red,
        parent=food_parent
    )
    food_entity.food_pos = pos


def create_snake_segment(gx, gy, is_head=False):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=grid_to_world(gx, gy),
        color=color.green if not is_head else color.color(120, 200, 50),
        parent=snake_body_parent
    )
    return seg


def init_game():
    global snake_body, direction, pending_direction, score, game_over
    global move_timer, current_speed
    global food_entity, game_over_text, restart_text

    destroy(snake_body_parent)
    destroy(food_parent)
    snake_body_parent = Entity()
    food_parent = Entity()
    food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_body = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]

    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    for i, (gx, gy) in enumerate(snake_body):
        create_snake_segment(gx, gy, is_head=(i == 0))

    spawn_food()
    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, pending_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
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
    global direction, pending_direction, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = pending_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))

    ate = False
    if food_entity and (new_x, new_y) == food_entity.food_pos:
        score += 1
        ate = True
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)

    if not ate:
        snake_body.pop()

    for i, entity in enumerate(snake_body_parent.children):
        gx, gy = snake_body[i]
        entity.position = grid_to_world(gx, gy)
        if i == 0:
            entity.color = color.color(120, 200, 50)
        else:
            t = i / max(len(snake_body) - 1, 1)
            entity.color = color.lerp(color.color(120, 180, 50), color.color(60, 100, 30), t)

    if ate:
        spawn_food()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.4 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
