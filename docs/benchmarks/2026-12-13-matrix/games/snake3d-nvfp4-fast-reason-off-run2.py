from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 2, 0.2, GRID_SIZE * CELL_SIZE + 2),
    y=-0.1,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_mat = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.04, 0.01, GRID_SIZE * CELL_SIZE),
           x=pos, y=0.01, color=grid_line_mat)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.04),
           z=pos, y=0.01, color=grid_line_mat)

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
wall_t = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
       z=half + wall_t / 2, y=wall_h / 2, color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
       z=-half - wall_t / 2, y=wall_h / 2, color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
       x=half + wall_t / 2, y=wall_h / 2, color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
       x=-half - wall_t / 2, y=wall_h / 2, color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.8, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=2.5, color=color.red, font='Consolas')
restart_text = Text(text='', position=(0, -0.1), origin='center',
                    scale=1.5, color=color.yellow, font='Consolas')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                     position=(wx, CELL_SIZE * 0.35, wz),
                     color=color.rgb(0, 200, 50),
                     shader=lit_with_shadows_shader)
    else:
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                     position=(wx, CELL_SIZE * 0.3, wz),
                     color=color.rgb(0, 160, 50),
                     shader=lit_with_shadows_shader)
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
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
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.rgb(220, 30, 30),
                         shader=lit_with_shadows_shader)


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity, food_pos
    global game_over_text, restart_text

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))

    for idx, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update_snake_visuals():
    for i, seg in enumerate(snake_segments):
        if i < len(snake_segments):
            entity_idx = i
            if entity_idx < len(snake_segments):
                pass
    for idx, (gx, gz) in enumerate(snake_segments):
        wx, wz = grid_to_world(gx, gz)
        if idx == 0:
            snake_visuals[idx].position = (wx, CELL_SIZE * 0.35, wz)
            snake_visuals[idx].color = color.rgb(0, 200, 50)
        else:
            snake_visuals[idx].position = (wx, CELL_SIZE * 0.3, wz)
            t = idx / max(len(snake_segments) - 1, 1)
            g = int(160 - 60 * t)
            snake_visuals[idx].color = color.rgb(0, g, 50)


snake_visuals = []


def rebuild_visuals():
    global snake_visuals
    for v in snake_visuals:
        destroy(v)
    snake_visuals = []
    for idx, (gx, gz) in enumerate(snake_segments):
        seg = create_snake_segment(gx, gz, is_head=(idx == 0))
        snake_visuals.append(seg)


def step():
    global snake_segments, snake_direction, next_direction, score
    global current_speed, food_entity, food_pos

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    if (new_x, new_z) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        snake_segments.pop()

    rebuild_visuals()


def input(key):
    global next_direction, game_over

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


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        step()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.15


init_game()
app.run()
