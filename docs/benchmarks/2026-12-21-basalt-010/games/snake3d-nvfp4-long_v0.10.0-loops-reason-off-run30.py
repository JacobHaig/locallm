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

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38),
                  scale=1.5, color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gy, is_head=False):
    wx, wz = grid_to_world(gx, gy)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=seg, model='sphere', scale=0.2,
                       position=(-0.2, 0.15, 0.3), color=color.white)
        Entity(parent=eye_l, model='sphere', scale=0.5,
               position=(0, 0, 0.05), color=color.black)
        eye_r = Entity(parent=seg, model='sphere', scale=0.2,
                       position=(0.2, 0.15, 0.3), color=color.white)
        Entity(parent=eye_r, model='sphere', scale=0.5,
               position=(0, 0, 0.05), color=color.black)
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.5, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, current_speed, food_entity, food_position, move_timer

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gy = start_y - i
        snake_segments.append((gx, gy))
        create_snake_segment(gx, gy, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    speed_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_snake():
    global snake_segments, snake_direction, next_direction
    global score, food_position, current_speed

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

    ate = False
    if (new_x, new_y) == food_position:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        ate = True

    if not ate:
        snake_segments.pop()

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    for i, (gx, gy) in enumerate(snake_grid):
        pass

    for i, pos in enumerate(snake_segments):
        create_snake_segment(pos[0], pos[1], is_head=(i == 0))

    if ate:
        spawn_food()


snake_grid = []


def update(input):
    global next_direction, move_timer, game_over

    if game_over:
        if input.key == 'r':
            init_game()
        return

    if input.key in ('w', 'up'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif input.key in ('s', 'down'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif input.key in ('a', 'left'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif input.key in ('d', 'right'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        update_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.5 + abs(sin(time.time() * 3)) * 0.2


init_game()
app.run()
