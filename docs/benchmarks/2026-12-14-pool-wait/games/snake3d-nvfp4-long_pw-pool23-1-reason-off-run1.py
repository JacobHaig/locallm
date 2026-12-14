from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgba(180, 180, 200, 255))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 110, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 110, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.gray, origin=(-0.5, 0.5))

game_over_text = Text(text='', position=(0, 0.5), scale=3,
                      color=color.red, origin=(0, 0))
restart_text = Text(text='', position=(0, 0.35), scale=2,
                    color=color.yellow, origin=(0, 0))

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    wx, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.animation_anim = None
    food_entity.food_pos = pos


def create_snake():
    global snake_segments, snake_body
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_body = [(start_x, start_y), (start_x, start_y - 1), (start_x, start_y - 2)]
    snake_segments = []
    for i, (gx, gy) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gy)
        if i == 0:
            col = color.rgb(0, 200, 0)
            sc = CELL_SIZE * 0.85
        else:
            t = i / max(len(snake_body), 1)
            r = int(0 + t * 50)
            g = int(200 - t * 100)
            b = int(0 + t * 50)
            col = color.rgb(r, g, b)
            sc = CELL_SIZE * (0.8 - t * 0.2)
        seg = Entity(
            model='cube',
            scale=(sc, sc, sc),
            position=(wx, CELL_SIZE * 0.4, wz),
            color=col,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)


def rebuild_snake_visuals():
    global snake_segments
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    for i, (gx, gy) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gy)
        if i == 0:
            col = color.rgb(0, 200, 0)
            sc = CELL_SIZE * 0.85
        else:
            t = min(i / 30.0, 1.0)
            r = int(0 + t * 50)
            g = int(200 - t * 100)
            b = int(0 + t * 50)
            col = color.rgb(r, g, b)
            sc = CELL_SIZE * (0.8 - t * 0.15)
        seg = Entity(
            model='cube',
            scale=(sc, sc, sc),
            position=(wx, CELL_SIZE * 0.4, wz),
            color=col,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def restart_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval
    game_over = False
    game_over_text.text = ''
    restart_text.text = ''
    score = 0
    score_text.text = 'Score: 0'
    direction = (0, 1)
    next_direction = (0, 1)
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    move_timer = 0
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart_game()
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


def update(input):
    global direction, next_direction, snake_body, score
    global game_over, move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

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
    if food_entity and hasattr(food_entity, 'food_pos'):
        if (new_x, new_y) == food_entity.food_pos:
            ate = True
            score += 1
            score_text.text = f'Score: {score}'
            current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
            move_interval = current_speed
            speed_text.text = f'Speed: {len(snake_body)}'
            spawn_food()

    if not ate:
        snake_body.pop()

    rebuild_snake_visuals()

    if food_entity:
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += time.dt * 90


create_snake()
spawn_food()
speed_text.text = f'Speed: {len(snake_body)}'

app.run()
