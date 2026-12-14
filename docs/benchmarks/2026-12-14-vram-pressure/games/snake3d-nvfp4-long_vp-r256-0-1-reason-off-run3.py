from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(0, -0.5, 0), color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader,
    texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE / 2 + i
    Entity(model='plane', scale=(0.04, 1, GRID_SIZE), position=(pos, 0.01, 0),
           color=color.hex('3a7a33'), parent=grid_lines, unlit=True)
    Entity(model='plane', scale=(GRID_SIZE, 1, 0.04), position=(0, 0.01, pos),
           color=color.hex('3a7a33'), parent=grid_lines, unlit=True)

wall_color = color.hex('8B4513')
wall_height = 1.0
half = GRID_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE + 1, wall_height, 0.5),
           position=(0, wall_height / 2 - 0.5, -half - 0.25), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE + 1, wall_height, 0.5),
           position=(0, wall_height / 2 - 0.5, half + 0.25), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE + 1),
           position=(-half - 0.25, wall_height / 2 - 0.5, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE + 1),
           position=(half + 0.25, wall_height / 2 - 0.5, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.hex('ff3333'), font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=1.8, color=color.white, font='Consolas', enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube', scale=(0.9, 0.9, 0.9),
            position=(wx, 0.05, wz),
            color=color.hex('00cc44'),
            shader=lit_with_shadows_shader
        )
        Entity(model='sphere', scale=(0.25, 0.25, 0.25),
               position=(0.25, 0.2, 0.25), color=color.black, parent=seg)
        Entity(model='sphere', scale=(0.25, 0.25, 0.25),
               position=(0.25, 0.2, -0.25), color=color.black, parent=seg)
    else:
        seg = Entity(
            model='cube', scale=(0.85, 0.85, 0.85),
            position=(wx, 0.05, wz),
            color=color.hex('00aa33'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            if (gx, gz) not in occupied:
                free_cells.append((gx, gz))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=(wx, 0.4, wz),
        color=color.hex('ff2200'),
        shader=lit_with_shadows_shader
    )
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval, food_entity, food_position

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    move_timer = 0

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        seg.x = gx
        seg.z = start_z
        snake_segments.insert(0, seg)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, next_direction, score, game_over
    global move_timer, current_speed, move_interval

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0

    direction = next_direction

    head = snake_segments[0]
    new_gx = head.x + direction[0]
    new_gz = head.z + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.x == new_gx and seg.z == new_gz:
            end_game()
            return

    ate = (new_gx == food_position[0] and new_gz == food_position[1])

    new_wx, new_wz = grid_to_world(new_gx, new_gz)

    old_head = snake_segments.pop(0)
    old_head.destroy()

    new_head = create_snake_segment(new_gx, new_gz, is_head=True)
    new_head.x = new_gx
    new_head.z = new_gz
    snake_segments.insert(0, new_head)

    if not ate:
        tail = snake_segments.pop()
        tail.destroy()
    else:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        spawn_food()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + 0.15 * abs(sin(time.time() * 3))


init_game()
app.run()
