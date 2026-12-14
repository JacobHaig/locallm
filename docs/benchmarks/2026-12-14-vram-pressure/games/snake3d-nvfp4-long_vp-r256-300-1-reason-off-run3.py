from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.08

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
Sky(color=color.rgb(25, 25, 50))

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.01, 0), color=color.rgb(34, 85, 34),
               shader=lit_with_shadows_shader)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    grid_lines.append(Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE),
                             position=(pos, 0.01, 0), color=color.rgb(50, 110, 50)))
    grid_lines.append(Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03),
                             position=(0, 0.01, pos), color=color.rgb(50, 110, 50)))

wall_color = color.rgb(80, 80, 80)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
           position=(0, wall_h / 2, half + 0.15), color=wall_color, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
           position=(0, wall_h / 2, -half - 0.15), color=wall_color, collider='box'),
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_h / 2, 0), color=wall_color, collider='box'),
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_h / 2, 0), color=wall_color, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='Consolas')
restart_text = Text(text='', position=(0, -0.15), scale=1.8, color=color.yellow,
                    origin=(0, 0), enabled=False, font='Consolas')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def create_snake_segment(gx, gy, is_head=False):
    c = color.rgb(0, 200, 50) if is_head else color.rgb(0, 160, 50)
    e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
               position=grid_to_world(gx, gy), color=c,
               shader=lit_with_shadows_shader)
    return e


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_body)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=grid_to_world(*food_pos), color=color.rgb(255, 50, 50),
                         shader=lit_with_shadows_shader)


def init_game():
    global snake_body, snake_segments, snake_direction, next_direction
    global score, game_over, current_speed, move_timer
    global food_entity, food_pos, game_over_text, restart_text

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    for i, (gx, gy) in enumerate(snake_body):
        snake_segments.append(create_snake_segment(gx, gy, is_head=(i == 0)))

    score_text.text = f'Score: {score}'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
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


def update(input_dt):
    global snake_direction, next_direction, snake_body, snake_segments
    global score, current_speed, move_timer, game_over, food_pos

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0.0

    snake_direction = next_direction

    head_x, head_y = snake_body[0]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))

    ate = (new_x == food_pos[0] and new_y == food_pos[1])

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        removed = snake_body.pop()
        if snake_segments:
            destroy(snake_segments[-1])
            snake_segments.pop()

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        seg.animate_position(grid_to_world(gx, gy), duration=current_speed * 0.8,
                             curve=curve.linear)
        if i == 0:
            seg.color = color.rgb(0, 220, 50)
        else:
            t = min(i / len(snake_body), 1.0)
            r = int(0 + t * 20)
            g = int(180 - t * 80)
            b = int(50 - t * 20)
            seg.color = color.rgb(r, g, b)

    if food_entity:
        food_entity.y = 0.35 + abs(sin(time.time() * 3)) * 0.15
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
