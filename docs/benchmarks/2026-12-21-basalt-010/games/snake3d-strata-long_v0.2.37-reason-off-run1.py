from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(34, 85, 34), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50), parent=grid_lines)

wall_color = color.rgb(100, 60, 30)
wall_height = 1.0
wall_y = wall_height / 2 - 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
           position=(0, wall_y, half + 0.25), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
           position=(0, wall_y, -half - 0.25), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
           position=(half + 0.25, wall_y, 0), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
           position=(-half - 0.25, wall_y, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_models = []
direction = (1, 0)
next_direction = (1, 0)
food = None
food_model = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0, wz)


def spawn_food():
    global food, food_model
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    food = random.choice(free_cells)
    if food_model:
        destroy(food_model)
    pos = grid_to_world(food[0], food[1])
    food_model = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                        position=(pos[0], 0.1, pos[2]), color=color.red)


def init_game():
    global snake_segments, snake_models, direction, next_direction, food, food_model
    global score, game_over, current_speed, move_timer

    for m in snake_models:
        destroy(m)
    snake_models.clear()
    snake_segments.clear()
    if food_model:
        destroy(food_model)
        food_model = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_segments.append((start_x - i, start_y))

    for seg in snake_segments:
        pos = grid_to_world(seg[0], seg[1])
        m = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=(pos[0], 0.1, pos[2]), color=color.green)
        snake_models.append(m)

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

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


def update(dt):
    global direction, next_direction, score, game_over, current_speed, move_timer

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0.0

    direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)
    pos = grid_to_world(new_head[0], new_head[1])

    if new_head == food:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
        new_pos = grid_to_world(snake_segments[-1][0], snake_segments[-1][1])
        m = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=(new_pos[0], 0.1, new_pos[2]), color=color.green)
        snake_models.append(m)
    else:
        snake_segments.pop()

    for i, seg in enumerate(snake_segments):
        pos = grid_to_world(seg[0], seg[1])
        snake_models[i].position = (pos[0], 0.1, pos[2])
        if i == 0:
            snake_models[i].color = color.rgb(0, 200, 0)
        else:
            shade = max(80, 200 - i * 5)
            snake_models[i].color = color.rgb(0, shade, 0)


def input(key):
    global next_direction, game_over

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
