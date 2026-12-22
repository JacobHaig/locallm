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
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_body = []
snake_head = None
food_entity = None
snake_cells = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0, wz)


def spawn_food():
    global food_entity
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
    wx, wy, wz = grid_to_world(pos[0], pos[1])
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                         position=(wx, wy + 0.1, wz), color=color.red)
    food_entity.rotation_y = 45


def init_game():
    global snake_body, snake_head, snake_cells, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_cells = []
    occupied = set()
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gy = start_y - i
        cell = (start_x, gy)
        snake_cells.append(cell)
        occupied.add(cell)
        wx, wy, wz = grid_to_world(cell[0], cell[1])
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=(wx, wy, wz), color=color.lime if i == 0 else color.green)
        snake_body.append(seg)

    snake_head = snake_body[0]
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    snake_head.color = color.red


def update():
    global direction, next_direction, score, game_over, move_timer, current_speed

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up'] or held_keys['w']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down'] or held_keys['s']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left'] or held_keys['a']:
        if direction != (0, 1):
            next_direction = (-1, 0)
    if held_keys['right'] or held_keys['d']:
        if direction != (0, -1):
            next_direction = (1, 0)

    direction = next_direction

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    head = snake_cells[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in occupied:
        end_game()
        return

    snake_cells.insert(0, new_head)
    occupied.add(new_head)

    wx, wy, wz = grid_to_world(new_head[0], new_head[1])
    new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     position=(wx, wy, wz), color=color.green)
    snake_body.insert(0, new_seg)

    if new_head[0] == int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5) and \
       new_head[1] == int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5):
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}'
        spawn_food()
    else:
        old = snake_cells.pop()
        occupied.discard(old)
        if len(snake_body) > 1:
            destroy(snake_body.pop())

    for i, seg in enumerate(snake_body):
        cell = snake_cells[i]
        wx, wy, wz = grid_to_world(cell[0], cell[1])
        seg.position = (wx, wy, wz)
        if i == 0:
            seg.color = color.lime
        else:
            t = i / max(len(snake_body) - 1, 1)
            r = int(34 + (0) * t)
            g = int(200 - 100 * t)
            b = int(34)
            seg.color = color.rgb(r, g, b)

    if food_entity:
        food_entity.rotation_y += 90 * time.dt / current_speed if current_speed > 0 else 0


init_game()
app.run()
