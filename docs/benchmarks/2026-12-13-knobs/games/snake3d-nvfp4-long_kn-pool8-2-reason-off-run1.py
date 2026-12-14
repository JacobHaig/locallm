from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
EditorCamera()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50), parent=grid_lines)

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_materials = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
move_delay = MOVE_DELAY_START
move_timer = 0
game_over = False
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(gx, gy, is_head=False):
    c = color.rgb(0, 200, 0) if is_head else color.rgb(30, 160, 30)
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gy),
        color=c,
        shader=lit_with_shadows_shader
    )
    snake_segments.append(e)
    return e


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    fx, fy = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(fx, fy),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = (fx, fy)


def init_game():
    global snake_segments, snake_body, direction, next_direction, score
    global move_delay, move_timer, game_over, food_entity

    for e in snake_segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    move_delay = MOVE_DELAY_START
    move_timer = 0
    game_over = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gy = start_y - i
        snake_body.append((gx, gy))
        create_snake_segment(gx, gy, is_head=(i == 0))

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update_snake():
    global direction, next_direction, score, move_delay, food_entity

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
    if food_entity and (new_x, new_y) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, move_delay - SPEED_INCREMENT)

    if not ate:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        seg.position = grid_to_world(gx, gy)
        if i == 0:
            seg.color = color.rgb(0, 220, 0)
        else:
            t = i / max(len(snake_body) - 1, 1)
            r = int(20 + 10 * t)
            g = int(180 - 60 * t)
            seg.color = color.rgb(r, g, 30)

    if ate:
        new_seg = create_snake_segment(snake_body[-1][0], snake_body[-1][1])
        snake_segments.append(new_seg)
        spawn_food()


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_delay:
        move_timer = 0
        update_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.4 + 0.15 * abs(sin(time.time() * 3))


init_game()
app.run()
