from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_DECREASE = 0.004

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionLight()
EditorCamera()

sky = Entity(model='plane', scale=100, texture='white_cube',
             texture_scale=(10, 10), color=color.from_hex('#1a1a2e'),
             y=-0.5, shader=unlit_shader)

grid_lines = Entity(parent=sky, model='plane', scale=GRID * CELL,
                    color=color.from_hex('#2a2a4a'), y=0.01)

for i in range(GRID + 1):
    pos = (i - GRID / 2) * CELL
    Entity(model='cube', scale=(0.03, 0.02, GRID * CELL),
           position=(pos, 0.02, 0), color=color.from_hex('#3a3a5c'),
           parent=sky, shader=unlit_shader)
    Entity(model='cube', scale=(GRID * CELL, 0.02, 0.03),
           position=(0, 0.02, pos), color=color.from_hex('#3a3a5c'),
           parent=sky, shader=unlit_shader)

wall_color = color.from_hex('#4a4a7a')
wall_h = 0.6
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.5, color=color.gray)

game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='Consolas',
                      enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.08),
                    origin='center', scale=2, color=color.orange,
                    font='Consolas', enabled=False)

snake_body = []
snake_head = None
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_growing = False


def grid_to_world(gx, gy):
    wx = (gx - GRID / 2 + 0.5) * CELL
    wz = (gy - GRID / 2 + 0.5) * CELL
    return wx, wz


def create_snake_segment(gx, gy, is_head=False):
    wx, wz = grid_to_world(gx, gy)
    if is_head:
        e = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.7, CELL * 0.9),
                   position=(wx, CELL * 0.35, wz),
                   color=color.from_hex('#00e676'),
                   texture='white_cube', collider='box')
    else:
        e = Entity(model='cube', scale=(CELL * 0.85, CELL * 0.6, CELL * 0.85),
                   position=(wx, CELL * 0.3, wz),
                   color=color.from_hex('#00c853'),
                   texture='white_cube')
    return e


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if not free:
        end_game()
        return
    fx, fy = random.choice(free)
    wx, wz = grid_to_world(fx, fy)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                         position=(wx, CELL * 0.35, wz),
                         color=color.from_hex('#ff1744'),
                         texture='white_cube')
    food_entity.rotation_y = 45


def init_game():
    global snake_body, snake_head, direction, next_direction, score
    global game_over, move_timer, current_speed, snake_growing, food_entity

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_head = None
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_growing = False

    start_x = GRID // 2
    start_y = GRID // 2
    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_y)
        snake_body.append((gx, start_y))

    snake_head = snake_body[0]

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    if snake_head:
        snake_head.color = color.red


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


def update():
    global direction, next_direction, score, move_timer, current_speed
    global snake_growing, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    hx, hy = snake_body[0]
    nx = hx + direction[0]
    ny = hy + direction[1]

    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return

    if (nx, ny) in snake_body:
        end_game()
        return

    new_seg = create_snake_segment(nx, ny, is_head=True)
    old_head = create_snake_segment(hx, hy)
    old_head.color = color.from_hex('#00c853')
    old_head.scale = (CELL * 0.85, CELL * 0.6, CELL * 0.85)

    if snake_head:
        snake_head.color = color.from_hex('#00c853')
        snake_head.scale = (CELL * 0.85, CELL * 0.6, CELL * 0.85)

    snake_head = new_seg
    snake_body.insert(0, (nx, ny))

    if (nx, ny) == (int((food_entity.x / CELL) + GRID / 2 - 0.5),
                     int((food_entity.z / CELL) + GRID / 2 - 0.5)):
        score += 10
        score_text.text = f'Score: {score}'
        snake_growing = True
        current_speed = max(SPEED_MIN, current_speed - SPEED_DECREASE)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        if not snake_growing:
            removed = snake_body.pop()
            rx, ry = removed
            for e in snake_body:
                pass
            for entity in []:
                pass
            destroy_snake_tail()
        else:
            snake_growing = False


def destroy_snake_tail():
    if len(snake_body) > 0:
        tail = snake_body[-1]
        for e in scene.entities:
            if e.parent == camera.parent and hasattr(e, 'model'):
                wx, wz = grid_to_world(tail[0], tail[1])
                if (abs(e.x - wx) < 0.1 and abs(e.z - wz) < 0.1
                        and e not in snake_body):
                    pass
        snake_body.pop()


class SnakeGame:
    pass


game = SnakeGame()

snake_entities = []


def create_segment(gx, gy, is_head=False):
    wx, wz = grid_to_world(gx, gy)
    if is_head:
        e = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.7, CELL * 0.9),
                   position=(wx, CELL * 0.35, wz),
                   color=color.from_hex('#00e676'))
    else:
        e = Entity(model='cube', scale=(CELL * 0.85, CELL * 0.6, CELL * 0.85),
                   position=(wx, CELL * 0.3, wz),
                   color=color.from_hex('#00c853'))
    snake_entities.append(e)
    return e


def clear_snake():
    global snake_entities
    for e in snake_entities:
        if e:
            destroy(e)
    snake_entities = []


def full_init():
    global snake_body, snake_head, direction, next_direction, score
    global game_over, move_timer, current_speed, snake_growing, food_entity

    clear_snake()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = []
    snake_head = None
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    snake_growing = False

    start_x = GRID // 2
    start_y = GRID // 2
    for i in range(3):
        gx = start_x - i
        seg = create_segment(gx, start_y)
        snake_body.append((gx, start_y))

    snake_head = snake_body[0]

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = True
    restart_text.text = ''
    game_over_text.text = ''

    spawn_food()


def full_update():
    global direction, next_direction, score, move_timer, current_speed
    global snake_growing, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    hx, hy = snake_body[0]
    nx = hx + direction[0]
    ny = hy + direction[1]

    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        do_game_over()
        return

    if (nx, ny) in snake_body:
        do_game_over()
        return

    ate = False
    if food_entity:
        fx = int(round(food_entity.x / CELL + GRID / 2 - 0.5))
        fy = int(round(food_entity.z / CELL + GRID / 2 - 0.5))
        if (nx, ny) == (fx, fy):
            ate = True

    if snake_head:
        snake_head.color = color.from_hex('#00c853')
        snake_head.scale = (CELL * 0.85, CELL * 0.6, CELL * 0.85)

    new_head = create_segment(nx, ny, is_head=True)
    snake_body.insert(0, (nx, ny))
    snake_head = new_head

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_DECREASE)
        speed_text.text = f'Length: {len(snake_body)}'
        spawn_food()
    else:
        tail = snake_body.pop()
        if len(snake_entities) > len(snake_body):
            idx = snake_entities.index(new_head)
            tail_entity = snake_entities[idx + len(snake_body)]
            destroy(tail_entity)
            snake_entities.remove(tail_entity)


def do_game_over():
    global game_over
    game_over = True
    if snake_head:
        snake_head.color = color.red
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def input_handler(key):
    global direction, next_direction, game_over

    if key == 'r':
        full_init()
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


def input(key):
    input_handler(key)


def update():
    full_update()


full_init()
app.run()
