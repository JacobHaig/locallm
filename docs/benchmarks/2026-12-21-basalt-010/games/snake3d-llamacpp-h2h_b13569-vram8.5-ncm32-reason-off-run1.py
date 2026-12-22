from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.color = color.rgb(30, 30, 30)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(34, 85, 34), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0),
           color=color.rgb(50, 110, 50), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02), position=(0, 0.01, pos),
           color=color.rgb(50, 110, 50), parent=grid_lines)

for x in range(-1, GRID_SIZE + 1):
    for z in [-1, GRID_SIZE]:
        Entity(model='cube', scale=(CELL_SIZE, 0.8, CELL_SIZE),
               position=((x - GRID_SIZE / 2 + 0.5) * CELL_SIZE, 0, (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE),
               color=color.rgb(100, 60, 30))
for z in range(-1, GRID_SIZE + 1):
    for x in [-1, GRID_SIZE]:
        Entity(model='cube', scale=(CELL_SIZE, 0.8, CELL_SIZE),
               position=((x - GRID_SIZE / 2 + 0.5) * CELL_SIZE, 0, (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE),
               color=color.rgb(100, 60, 30))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray)

game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)

snake_segments = []
snake_models = []
food = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
paused = False
move_timer = 0
current_speed = BASE_SPEED
head_grid = (0, 0)
snake_body = []


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def spawn_food():
    global food
    free_cells = []
    occupied = set(snake_body)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        if food is None:
            food = Entity(model='cube', scale=0.7, color=color.rgb(255, 50, 50),
                          texture='white_cube')
        food.position = grid_to_world(*pos)
        food.grid_pos = pos
    else:
        end_game()


def init_game():
    global snake_segments, snake_models, direction, next_direction, score
    global game_over, move_timer, current_speed, head_grid, snake_body, food

    for seg in snake_models:
        destroy(seg)
    snake_models.clear()
    snake_body.clear()

    if food:
        destroy(food)
        food = None

    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    game_over_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))

    for i, (gx, gz) in enumerate(snake_body):
        if i == 0:
            seg = Entity(model='cube', scale=0.9, color=color.rgb(0, 200, 0),
                         texture='white_cube', position=grid_to_world(gx, gz))
        else:
            shade = max(100, 200 - i * 10)
            seg = Entity(model='cube', scale=0.85, color=color.rgb(0, shade, 0),
                         texture='white_cube', position=grid_to_world(gx, gz))
        snake_models.append(seg)

    head_grid = snake_body[0]
    score_text.text = 'Score: 0'
    speed_text.text = ''
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, head_grid, food

    if game_over:
        if held_keys['r']:
            init_game()
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        direction = next_direction

        hx, hz = snake_body[0]
        nx = hx + int(direction.x)
        nz = hz + int(direction.z)

        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            end_game()
            return

        if (nx, nz) in snake_body:
            end_game()
            return

        snake_body.insert(0, (nx, nz))

        ate = False
        if food and (nx, nz) == food.grid_pos:
            score += 10
            score_text.text = f'Score: {score}'
            current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {1.0/current_speed:.1f} steps/s'
            ate = True
            spawn_food()

        if not ate:
            snake_body.pop()

        for i, seg in enumerate(snake_models):
            if i < len(snake_body):
                seg.position = grid_to_world(*snake_body[i])

        head_grid = snake_body[0]


def input(key):
    global next_direction, direction

    if game_over:
        return

    if key in ['up arrow', 'w']:
        if direction.z != 1:
            next_direction = Vec3(0, 0, -1)
    elif key in ['down arrow', 's']:
        if direction.z != -1:
            next_direction = Vec3(0, 0, 1)
    elif key in ['left arrow', 'a']:
        if direction.x != 1:
            next_direction = Vec3(-1, 0, 0)
    elif key in ['right arrow', 'd']:
        if direction.x != -1:
            next_direction = Vec3(1, 0, 0)


init_game()
app.run()
