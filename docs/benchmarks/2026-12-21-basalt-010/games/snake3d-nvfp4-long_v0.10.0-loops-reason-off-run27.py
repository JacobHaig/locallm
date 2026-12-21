from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(y=30, shadows=True)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='quad', scale=(GRID_SIZE * CELL_SIZE, 0.01, 1),
           position=(0, 0, pos), rotation=(90, 0, 0), color=color.dark_gray, parent=grid_lines)
    Entity(model='quad', scale=(0.01, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=color.dark_gray, parent=grid_lines)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.01, 0), color=color.from_hex('#2a2a2a'), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

wall_color = color.from_hex('#555555')
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
pending_directions = []


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def create_snake_segment(gx, gy, is_head=False):
    c = color.lime if is_head else color.green
    e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
               position=grid_to_world(gx, gy), color=c)
    return e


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
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=grid_to_world(pos[0], pos[1]), color=color.red)
    food_entity.y = 0.35


def init_game():
    global snake_segments, snake_body, direction, next_direction, score, game_over
    global move_timer, current_speed, food_entity, pending_directions

    for e in snake_segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    pending_directions = []
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gy = start_y - i
        snake_body.append((gx, gy))
        snake_segments.append(create_snake_segment(gx, gy, is_head=(i == 0)))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def get_direction_vec(d):
    return d


def update():
    global direction, next_direction, score, move_timer, current_speed, game_over, pending_directions

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    if pending_directions:
        direction = pending_directions.pop(0)
    elif next_direction != (-direction[0], -direction[1]):
        direction = next_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))
    head = create_snake_segment(new_x, new_y, is_head=True)
    snake_segments.insert(0, head)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.green

    if (new_x, new_y) == (food_entity.x // CELL_SIZE + GRID_SIZE // 2 - 0.5,
                           food_entity.z // CELL_SIZE + GRID_SIZE // 2 - 0.5):
        pass

    food_gx = int(round(food_entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    food_gy = int(round(food_entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))

    if (new_x, new_y) == (food_gx, food_gy):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        tail = snake_body[-1]
        snake_body.append(tail)
        snake_segments.append(create_snake_segment(tail[0], tail[1]))
        spawn_food()
    else:
        removed = snake_segments.pop()
        snake_body.pop()
        destroy(removed)

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        target = grid_to_world(gx, gy)
        seg.animate_position(target, duration=0.05)


def input(key):
    global next_direction, pending_directions, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = (0, 1)
    elif key in ('down arrow', 's'):
        new_dir = (0, -1)
    elif key in ('left arrow', 'a'):
        new_dir = (-1, 0)
    elif key in ('right arrow', 'd'):
        new_dir = (1, 0)

    if new_dir:
        if pending_directions:
            last = pending_directions[-1]
        else:
            last = next_direction
        if new_dir != (-last[0], -last[1]) and new_dir != last:
            pending_directions.append(new_dir)


init_game()
app.run()
