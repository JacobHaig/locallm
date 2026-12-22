from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (52, 0, 0)
Direction = Entity(parent=camera, ui=True)

DirectionLit = Entity(parent=Direction, model='cube', color=color.white,
                      shader=lit_with_shadows_shader, scale=(0.02, 0.02, 0.02))
DirectionLit.origin_y = 0.5

floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.rgb(34, 85, 34), collider='box')

grid_lines = []
for i in range(GRID_SIZE + 1):
    grid_lines.append(Entity(model='cube', position=(i - 0.5, 0.01, GRID_SIZE / 2 - 0.5),
                             scale=(0.02, 0.01, GRID_SIZE), color=color.rgb(50, 110, 50)))
    grid_lines.append(Entity(model='cube', position=(GRID_SIZE / 2 - 0.5, 0.01, i - 0.5),
                             scale=(GRID_SIZE, 0.01, 0.02), color=color.rgb(50, 110, 50)))

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
wall_t = 0.3
walls = [
    Entity(model='cube', position=(GRID_SIZE / 2 - 0.5, wall_h / 2, -1),
           scale=(GRID_SIZE + 2, wall_h, wall_t), color=wall_color, collider='box'),
    Entity(model='cube', position=(GRID_SIZE / 2 - 0.5, wall_h / 2, GRID_SIZE - 0.5 + 1),
           scale=(GRID_SIZE + 2, wall_h, wall_t), color=wall_color, collider='box'),
    Entity(model='cube', position=(-1, wall_h / 2, GRID_SIZE / 2 - 0.5),
           scale=(wall_t, wall_h, GRID_SIZE + 2), color=wall_color, collider='box'),
    Entity(model='cube', position=(GRID_SIZE - 0.5 + 1, wall_h / 2, GRID_SIZE / 2 - 0.5),
           scale=(wall_t, wall_h, GRID_SIZE + 2), color=wall_color, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white,
                  font='Consolas', parent=Direction)
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red,
                      origin=(0, 0), parent=Direction, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12), scale=1.5,
                    color=color.orange, origin=(0, 0), parent=Direction, enabled=False)

snake_material = lit_with_shadows_shader
snake_segments = []
food = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
pending_directions = []


def create_snake_segment(pos, is_head=False):
    seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                 position=(pos[0], 0.45, pos[1]),
                 color=color.lime if not is_head else color.green,
                 shader=snake_material)
    return seg


def spawn_food():
    global food
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                  position=(pos[0], 0.45, pos[1]),
                  color=color.red, shader=snake_material)


def init_game():
    global snake_body, snake_segments, direction, next_direction, score
    global game_over, move_timer, current_speed, food, pending_directions

    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    if food:
        destroy(food)
        food = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    pending_directions = []
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    for i, pos in enumerate(snake_body):
        seg = create_snake_segment(pos, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.rgb(150, 50, 50)


def get_input_direction(key):
    mapping = {
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    return mapping.get(key)


def input(key):
    global direction, next_direction, pending_directions

    if key == 'r':
        if game_over:
            init_game()
        return

    if game_over:
        return

    new_dir = get_input_direction(key)
    if new_dir is None:
        return

    last_dir = pending_directions[-1] if pending_directions else next_direction
    if (new_dir[0] + last_dir[0] == 0 and new_dir[1] + last_dir[1] == 0):
        return
    if new_dir == last_dir:
        return

    if len(pending_directions) < 3:
        pending_directions.append(new_dir)


def update_snake():
    global snake_body, direction, next_direction, score, current_speed
    global pending_directions

    if pending_directions:
        next_direction = pending_directions.pop(0)

    direction = next_direction
    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)

    ate = False
    if food and new_head == (int(food.x), int(food.z)):
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    if not ate:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        seg.position = (snake_body[i][0], 0.45, snake_body[i][1])

    while len(snake_segments) < len(snake_body):
        pos = snake_body[len(snake_segments)]
        seg = create_snake_segment(pos, is_head=False)
        snake_segments.append(seg)

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.green
            seg.scale = (0.9, 0.9, 0.9)
        else:
            brightness = max(0.3, 1.0 - i * 0.02)
            seg.color = color.lerp(color.lime, color.green, min(i / 20.0, 1.0))
            s = max(0.6, 0.9 - i * 0.005)
            seg.scale = (s, s, s)


def update(dt):
    global move_timer

    if food:
        food.rotation_y += dt * 90
        food.y = 0.45 + 0.15 * abs(sin(time.real_time * 3))

    if game_over:
        return

    move_timer += dt
    if move_timer >= current_speed:
        move_timer -= current_speed
        update_snake()


init_game()
app.run()
