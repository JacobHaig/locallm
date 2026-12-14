from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

wall_thickness = 0.3
wall_height = 0.8
wall_color = color.from_hex('#8B4513')
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader)

grid_line_color = color.rgba(255, 255, 255, 30)
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE), y=0.01, x=pos, color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02), y=0.01, z=pos, color=grid_line_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))

snake_material = lit_with_shadows_shader
snake_body = []
snake_direction = [1, 0]
next_direction = [1, 0]
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED
paused = False


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity, food_position
    occupied = set((s.x, s.y) for s in snake_body)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(food_position[0], food_position[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.4, wz),
        color=color.red,
        shader=snake_material
    )


def init_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity, food_position

    for s in snake_body:
        destroy(s)
    snake_body = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_direction = [1, 0]
    next_direction = [1, 0]
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED

    for i in range(3):
        gx = start_x - i
        wx, wz = grid_to_world(gx, start_y)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.45, wz),
            color=color.green if i > 0 else color.lime,
            shader=snake_material
        )
        seg.x = gx
        seg.y = start_y
        snake_body.append(seg)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update():
    global snake_direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0

    snake_direction = list(next_direction)

    head = snake_body[0]
    new_gx = head.x + snake_direction[0]
    new_gy = head.y + snake_direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    for seg in snake_body:
        if seg.x == new_gx and seg.y == new_gy:
            end_game()
            return

    new_wx, new_wz = grid_to_world(new_gx, new_gy)

    new_head = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(new_wx, CELL_SIZE * 0.45, new_wz),
        color=color.lime,
        shader=snake_material
    )
    new_head.x = new_gx
    new_head.y = new_gy

    ate = False
    if food_position and new_gx == food_position[0] and new_gy == food_position[1]:
        ate = True

    if not ate:
        tail = snake_body.pop()
        destroy(tail)

    snake_body.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()

    for i, seg in enumerate(snake_body):
        wx, wz = grid_to_world(seg.x, seg.y)
        seg.y_pos = CELL_SIZE * 0.45
        if i == 0:
            seg.color = color.lime
        else:
            t = i / max(len(snake_body), 1)
            r = int(34 * (1 - t) + 0 * t)
            g = int(139 * (1 - t) + 80 * t)
            b = int(34 * (1 - t) + 34 * t)
            seg.color = color.rgb(r, g, b)


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != [0, 1]:
            next_direction = [0, 1]
    elif key in ('down arrow', 's'):
        if snake_direction != [0, -1]:
            next_direction = [0, -1]
    elif key in ('left arrow', 'a'):
        if snake_direction != [1, 0]:
            next_direction = [-1, 0]
    elif key in ('right arrow', 'd'):
        if snake_direction != [-1, 0]:
            next_direction = [1, 0]


init_game()
app.run()
