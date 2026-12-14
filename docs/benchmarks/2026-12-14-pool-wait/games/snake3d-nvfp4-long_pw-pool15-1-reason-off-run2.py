from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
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
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.8, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, bold=True)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.2, color=color.yellow, font='Consolas')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
current_speed = SPEED_START
move_timer = 0.0
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gy, is_head=False):
    col = color.from_hex('#00cc44') if not is_head else color.from_hex('#00ff55')
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=col,
        shader=lit_with_shadows_shader
    )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, current_speed, move_timer, food_entity, game_over_text
    global paused

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0
    paused = False

    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_y))
        create_snake_segment(gx, start_y, is_head=(i == 0))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def update_snake_visuals():
    for i, seg in enumerate(snake_segments):
        if i < len(snake_segments):
            entity = snake_segments[i]
    for i, (gx, gy) in enumerate(snake_segments):
        pass
    for i, seg_entity in enumerate(snake_entity_list):
        if i < len(snake_segments):
            gx, gy = snake_segments[i]
            seg_entity.position = grid_to_world(gx, gy)
            if i == 0:
                seg_entity.color = color.from_hex('#00ff55')
                seg_entity.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.85, CELL_SIZE * 0.95)
            else:
                brightness = max(0.3, 1.0 - i * 0.02)
                seg_entity.color = color.from_hex('#00cc44') * brightness


snake_entity_list = []


def rebuild_snake_visuals():
    global snake_entity_list
    for e in snake_entity_list:
        destroy(e)
    snake_entity_list = []
    for i, (gx, gy) in enumerate(snake_segments):
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gy),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        snake_entity_list.append(seg)


def update_snake_visuals():
    for i, seg_entity in enumerate(snake_entity_list):
        if i < len(snake_segments):
            gx, gy = snake_segments[i]
            seg_entity.position = grid_to_world(gx, gy)
            if i == 0:
                seg_entity.color = color.from_hex('#00ff55')
                seg_entity.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.85, CELL_SIZE * 0.95)
            else:
                t = min(i / 10.0, 1.0)
                r = lerp(0.0, 0.0, t)
                g = lerp(0.8, 0.4, t)
                b = lerp(0.27, 0.1, t)
                seg_entity.color = color(r, g, b)
                seg_entity.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9)


def step():
    global snake_segments, snake_direction, next_direction, score
    global current_speed, food_position, food_entity

    snake_direction = next_direction
    head_x, head_y = snake_segments[0]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_y))

    if (new_x, new_y) == food_position:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()
    else:
        snake_segments.pop()

    rebuild_snake_visuals()


def update(input):
    global move_timer, game_over, paused, next_direction

    if game_over:
        return

    if not paused:
        move_timer += time.dt
        if move_timer >= current_speed:
            move_timer = 0.0
            step()


def input(key):
    global next_direction, game_over, paused

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
