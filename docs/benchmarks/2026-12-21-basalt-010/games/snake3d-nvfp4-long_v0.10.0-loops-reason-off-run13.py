from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
EditorCamera()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(offset, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, offset), color=color.rgb(50, 120, 50))

wall_color = color.rgb(100, 70, 40)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center', visible=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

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


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_body = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    move_timer = 0

    for i, (gx, gz) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gz)
        c = color.lime if i == 0 else color.rgb(0, 180, 0)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425, wz),
            color=c,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.visible = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.visible = True


def update():
    global direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0

    direction = next_direction
    head_x, head_z = snake_body[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))
    wx, wz = grid_to_world(new_x, new_z)

    head_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(wx, CELL_SIZE * 0.425, wz),
        color=color.lime,
        shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, head_seg)

    if len(snake_segments) > 1:
        snake_segments[1].color = color.rgb(0, 180, 0)

    if food_entity:
        fw, fz_pos = food_entity.position.x, food_entity.position.z
        if abs(wx - fw) < 0.1 and abs(wz - fz_pos) < 0.1:
            score += 1
            score_text.text = f'Score: {score}'
            spawn_food()
            current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
            move_interval = current_speed
            speed_text.text = f'Speed: {1.0 / move_interval:.1f} steps/s'
        else:
            old = snake_body.pop()
            old_seg = snake_segments.pop()
            destroy(old_seg)

    if food_entity:
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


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
