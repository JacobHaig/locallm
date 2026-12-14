from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_DECREASE = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))

wall_color = color.rgb(100, 60, 30)
half = GRID_SIZE * CELL_SIZE / 2
wall_h = 0.6
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0.5, 0.5), enabled=False)

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(0, 200, 50) if is_head else color.rgb(0, 160, 40),
        shader=lit_with_shadows_shader
    )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s.x, s.z) for s in snake_grid)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    wx, wz = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.rgb(220, 30, 30),
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_grid, snake_direction, next_direction
    global food_entity, food_pos, score, game_over, move_timer, current_speed
    global game_over_text, restart_text, paused

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    snake_grid = []

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_grid.append((gx, start_z))
        snake_segments.append(create_snake_segment(gx, start_z, is_head=(i == 0)))

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    paused = False

    score_text.text = 'Score: 0'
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


def update():
    global snake_direction, next_direction, move_timer, current_speed
    global score, game_over, paused

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['escape']:
        application.quit()

    if not held_keys['w'] and not held_keys['up'] and not held_keys['s'] and \
       not held_keys['down'] and not held_keys['a'] and not held_keys['left'] and \
       not held_keys['d'] and not held_keys['right']:
        pass

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


def move_snake():
    global snake_direction, next_direction, score, current_speed

    snake_direction = next_direction
    head = snake_grid[0]
    new_x = head[0] + snake_direction[0]
    new_z = head[1] + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_grid:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    snake_grid.insert(0, (new_x, new_z))
    new_seg = create_snake_segment(new_x, new_z, is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        old_head = snake_segments[1]
        old_head.color = color.rgb(0, 160, 40)

    if len(snake_segments) > 1:
        snake_segments[-1].color = color.rgb(0, 160, 40)

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_DECREASE)
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail)
        snake_grid.pop()


def input(key):
    global next_direction

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
