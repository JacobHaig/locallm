from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgba(180, 180, 200, 255))

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(0, -0.5, 0), color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader, receive_shadows=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE / 2 + i
    grid_lines.append(Entity(
        model='cube', scale=(0.04, 0.01, GRID_SIZE),
        position=(pos, 0.01, 0), color=color.rgb(50, 110, 50)
    ))
    grid_lines.append(Entity(
        model='cube', scale=(GRID_SIZE, 0.01, 0.04),
        position=(0, 0.01, pos), color=color.rgb(50, 110, 50)
    ))

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
wall_t = 0.3
half = GRID_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
           position=(0, wall_h / 2, -half - wall_t / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
           position=(0, wall_h / 2, half + wall_t / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE),
           position=(-half - wall_t / 2, wall_h / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE),
           position=(half + wall_t / 2, wall_h / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.8, color=color.white,
                  font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.2, color=color.gray)

game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=3, color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.12),
                    origin=(0.5, 0.5), scale=1.5, color=color.yellow,
                    font='Consolas', enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = gx - GRID_SIZE / 2 + 0.5
    wz = gz - GRID_SIZE / 2 + 0.5
    return (wx, 0.35, wz)


def spawn_food():
    global food_entity
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=grid_to_world(*pos),
        color=color.red, shader=lit_with_shadows_shader
    )
    food_entity.food_grid = pos


def init_game():
    global snake_segments, snake_body, direction, pending_direction
    global score, game_over, move_timer, current_speed, occupied, food_entity

    for e in snake_segments:
        destroy(e)
    snake_segments = []
    snake_body = []
    occupied = set()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gz = start_z
        seg = Entity(
            model='cube', scale=(0.85, 0.7, 0.85),
            position=grid_to_world(gx, gz),
            color=color.rgb(0, 180 - i * 30, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
        snake_body.append((gx, gz))
        occupied.add((gx, gz))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.rgb(150, 30, 30)


def input(key):
    global direction, pending_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)


def update(input_dt):
    global direction, pending_direction, score, move_timer
    global current_speed, game_over

    if game_over:
        return

    direction = pending_direction
    move_timer += time.dt

    if move_timer < current_speed:
        return

    move_timer = 0.0

    head_x, head_z = snake_body[-1]
    dx, dz = direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_grid:
        ate = True

    new_seg = Entity(
        model='cube', scale=(0.85, 0.7, 0.85),
        position=grid_to_world(new_x, new_z),
        color=color.rgb(0, 200, 50),
        shader=lit_with_shadows_shader
    )
    snake_segments.append(new_seg)
    snake_body.append((new_x, new_z))
    occupied.add((new_x, new_z))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()
    else:
        old = snake_body.pop(0)
        occupied.discard(old)
        old_seg = snake_segments.pop(0)
        destroy(old_seg)

    for i, seg in enumerate(snake_segments):
        brightness = max(0, 200 - i * 5)
        seg.color = color.rgb(0, brightness, 30)

    if food_entity:
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
