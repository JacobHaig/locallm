from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

window.size = (1024, 768)
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False
sky.color = color.rgb(30, 30, 50)

camera.position = (GRID_SIZE * CELL_SIZE / 2, 22, GRID_SIZE * CELL_SIZE + 8)
camera.rotation = (45, 0, 0)
camera.fov = 50

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2, -0.05, GRID_SIZE * CELL_SIZE / 2),
    color=color.rgb(34, 80, 34),
    texture='white_cube'
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    x = i * CELL_SIZE
    h = Entity(
        model='cube', scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
        position=(x, 0.01, GRID_SIZE * CELL_SIZE / 2),
        color=color.rgb(50, 110, 50)
    )
    v = Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
        position=(GRID_SIZE * CELL_SIZE / 2, 0.01, x),
        color=color.rgb(50, 110, 50)
    )

wall_color = color.rgb(100, 60, 30)
wall_h = 0.6
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
           position=(GRID_SIZE * CELL_SIZE / 2, wall_h / 2, -0.1), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
           position=(GRID_SIZE * CELL_SIZE / 2, wall_h / 2, GRID_SIZE * CELL_SIZE + 0.1), color=wall_color),
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-0.1, wall_h / 2, GRID_SIZE * CELL_SIZE / 2), color=wall_color),
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(GRID_SIZE * CELL_SIZE + 0.1, wall_h / 2, GRID_SIZE * CELL_SIZE / 2), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, anchor='center', visible=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray, visible=False)

snake_body = []
snake_head_entity = None
food_entity = None
snake_cells = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def cell_to_world(cx, cy):
    return (cx * CELL_SIZE + CELL_SIZE / 2, 0.3, cy * CELL_SIZE + CELL_SIZE / 2)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    free = []
    occupied = set(snake_cells)
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        return
    pos = random.choice(free)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=cell_to_world(pos[0], pos[1]),
        color=color.rgb(220, 40, 40),
        texture='white_cube'
    )
    food_entity.rotation_y = 45


def init_game():
    global snake_body, snake_cells, direction, next_direction, score
    global game_over, move_timer, current_speed, move_interval
    global snake_head_entity, food_entity

    if snake_head_entity:
        destroy(snake_head_entity)
    for seg in snake_body:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_cells = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED

    start_x = GRID_SIZE // 4
    start_y = GRID_SIZE // 2

    for i in range(3):
        cx = start_x - i
        seg = Entity(
            model='cube', scale=(0.8, 0.6, 0.8),
            position=cell_to_world(cx, start_y),
            color=color.rgb(40, 160, 40),
            texture='white_cube'
        )
        snake_body.append(seg)
        snake_cells.append((cx, start_y))

    snake_head_entity = snake_body[0]
    snake_head_entity.color = color.rgb(20, 200, 20)
    snake_head_entity.scale = (0.85, 0.7, 0.85)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    restart_text.visible = False
    speed_text.visible = False


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.visible = True
    restart_text.visible = True
    speed_text.visible = True
    speed_text.text = f'Final Score: {score}'


def update():
    global direction, next_direction, move_timer, score, game_over
    global move_interval, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return

    move_timer = 0
    direction = next_direction

    head = snake_cells[0]
    new_x = head[0] + direction[0]
    new_y = head[1] + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_y)
    if new_pos in snake_cells:
        end_game()
        return

    snake_cells.insert(0, new_pos)
    world_pos = cell_to_world(new_x, new_y)

    head_seg = Entity(
        model='cube', scale=(0.85, 0.7, 0.85),
        position=world_pos,
        color=color.rgb(20, 200, 20),
        texture='white_cube'
    )
    snake_body.insert(0, head_seg)
    snake_head_entity = head_seg

    ate = False
    if food_entity:
        fx = int(round((food_entity.x - CELL_SIZE / 2) / CELL_SIZE))
        fy = int(round((food_entity.z - CELL_SIZE / 2) / CELL_SIZE))
        if (fx, fy) == new_pos:
            ate = True

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        spawn_food()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
        speed_text.visible = True
        speed_text.text = f'Speed: {move_interval:.3f}s'
    else:
        tail = snake_body.pop()
        destroy(tail)
        snake_cells.pop()

    for i, seg in enumerate(snake_body):
        seg.position = cell_to_world(snake_cells[i][0], snake_cells[i][1])

    if food_entity:
        food_entity.rotation_y += 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))

    if snake_head_entity:
        snake_head_entity.y = 0.35

init_game()
app.run()
