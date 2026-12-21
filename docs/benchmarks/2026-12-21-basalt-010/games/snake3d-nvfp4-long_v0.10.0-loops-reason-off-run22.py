from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#3a7a32'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.from_hex('#3a7a32'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=3, color=color.red, enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.yellow)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
pending_growth = 0


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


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
    fx, fy = random.choice(free)
    wx, wz = grid_to_world(fx, fy)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=(wx, 0.45, wz),
                         color=color.from_hex('#ff3333'),
                         shader=lit_with_shadows_shader)


def init_game():
    global snake_segments, snake_body, direction, next_direction, score
    global game_over, move_timer, current_speed, pending_growth, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    pending_growth = 0

    if food_entity:
        destroy(food_entity)
        food_entity = None

    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx, gy = start_x, start_y - i
        wx, wz = grid_to_world(gx, gy)
        seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                     position=(wx, 0.5, wz),
                     color=color.from_hex('#00cc44'),
                     shader=lit_with_shadows_shader)
        snake_segments.append(seg)
        snake_body.append((gx, gy))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, pending_growth

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer < current_speed:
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
    if food_entity:
        fx = int(food_entity.x / CELL_SIZE + GRID_SIZE / 2)
        fy = int(food_entity.z / CELL_SIZE + GRID_SIZE / 2)
        if (new_x, new_y) == (fx, fy):
            ate = True
            score += 1
            score_text.text = f'Score: {score}'
            current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(snake_body)}'
            pending_growth += 1

    if not ate:
        snake_body.pop()

    while len(snake_segments) < len(snake_body):
        last = snake_segments[-1]
        new_seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                         position=last.position,
                         color=color.from_hex('#00cc44'),
                         shader=lit_with_shadows_shader)
        snake_segments.append(new_seg)

    for i, (gx, gy) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gy)
        snake_segments[i].position = (wx, 0.5, wz)
        if i == 0:
            snake_segments[i].color = color.from_hex('#00ff55')
            snake_segments[i].scale = (0.9, 0.9, 0.9)
        else:
            shade = max(0.3, 1.0 - i * 0.02)
            snake_segments[i].color = color.from_hex('#00cc44') * shade
            snake_segments[i].scale = (0.85, 0.85, 0.85)

    if ate:
        spawn_food()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.45 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
