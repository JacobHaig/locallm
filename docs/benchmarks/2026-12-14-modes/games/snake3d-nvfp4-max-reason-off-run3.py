from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_line_color = color.rgb(50, 120, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
           position=(0, 0.01, pos), color=grid_line_color, unlit=True)

wall_color = color.rgb(100, 60, 30)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='Consolas')
speed_text = Text(text='', position=(0.85, 0.45), origin=(1, 0.5),
                  scale=1.5, color=color.yellow, font='Consolas')

snake_head_mat = color.rgb(0, 200, 50)
snake_body_mat = color.rgb(0, 160, 40)
food_mat = color.rgb(255, 50, 50)

snake_segments = []
snake_entities = []
direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
speed = INITIAL_SPEED
move_timer = 0.0
occupied = set()


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity, food_pos
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=(wx, wy, wz),
        color=food_mat,
        shader=lit_with_shadows_shader
    )


def add_segment(gx, gy):
    global snake_entities
    wx, wy, wz = grid_to_world(gx, gy)
    idx = len(snake_entities)
    if idx == 0:
        col = snake_head_mat
    else:
        col = snake_body_mat
    e = Entity(
        model='cube', scale=(0.85, 0.85, 0.85),
        position=(wx, wy, wz),
        color=col,
        shader=lit_with_shadows_shader
    )
    snake_entities.append(e)


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, speed, move_timer
    global food_entity, food_pos, occupied

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    occupied = set()
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    speed = INITIAL_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gy = start_y - i
        snake_segments.append((gx, gy))
        occupied.add((gx, gy))
        add_segment(gx, gy)

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    speed_text.text = f'Speed: {speed:.1f}'


def restart():
    init_game()


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart()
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


def check_collision(gx, gy):
    if gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE:
        return True
    return False


def game_step():
    global direction, next_direction, score, game_over, speed
    global snake_segments, food_pos

    direction = next_direction
    head_x, head_y = snake_segments[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if check_collision(new_x, new_y):
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    tail = snake_segments[-1]
    if (new_x, new_y) in occupied and (new_x, new_y) != tail:
        game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        return

    snake_segments.insert(0, (new_x, new_y))
    occupied.add((new_x, new_y))

    ate = False
    if food_pos and (new_x, new_y) == food_pos:
        ate = True
        score += 10
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {speed:.1f}'

    if not ate:
        removed = snake_segments.pop()
        occupied.discard(removed)

    for i, e in enumerate(snake_entities):
        if i < len(snake_segments):
            gx, gy = snake_segments[i]
            wx, wy, wz = grid_to_world(gx, gy)
            e.position = (wx, wy, wz)
            if i == 0:
                e.color = snake_head_mat
            else:
                e.color = snake_body_mat

    if ate:
        wx, wy, wz = grid_to_world(new_x, new_y)
        new_e = Entity(
            model='cube', scale=(0.85, 0.85, 0.85),
            position=(wx, wy, wz),
            color=snake_body_mat,
            shader=lit_with_shadows_shader
        )
        snake_entities.append(new_e)
        spawn_food()


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    interval = 1.0 / speed

    if move_timer >= interval:
        move_timer -= interval
        game_step()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.4 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
