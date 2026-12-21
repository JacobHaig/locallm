from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube', scale=(GRID_SIZE + 2, 0.1, GRID_SIZE + 2),
    y=-0.05, color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

border_color = color.from_hex('#1a3a18')
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE + 1, 0.15, 0.15),
           position=(0, 0.05, pos), color=border_color)
    Entity(model='cube', scale=(0.15, 0.15, GRID_SIZE + 1),
           position=(pos, 0.05, 0), color=border_color)

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            Entity(
                model='cube', scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                position=(x - HALF + 0.5, 0.01, z - HALF + 0.5),
                color=color.from_hex('#3a6b32')
            )

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5,
                  color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', visible=False)
title_text = Text(text='3D SNAKE', position=(0, 0.85), scale=2.5,
                  color=color.green, origin='center')

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.22
current_speed = base_speed
min_speed = 0.07
speed_increment = 0.008


def grid_to_world(gx, gz):
    return Vec3(gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def create_snake_segment(gx, gz, is_head=False):
    col = color.from_hex('#00cc44') if is_head else color.from_hex('#00aa33')
    e = Entity(
        model='cube', scale=(0.9, 0.9, 0.9),
        position=grid_to_world(gx, gz),
        color=col, shader=lit_with_shadows_shader
    )
    if is_head:
        eye_l = Entity(parent=e, model='sphere', scale=0.18,
                       position=(-0.25, 0.2, 0.35), color=color.black)
        eye_r = Entity(parent=e, model='sphere', scale=0.18,
                       position=(0.25, 0.2, 0.35), color=color.black)
    return e


def spawn_food():
    global food
    occupied = {(s.x + HALF - 0.5, s.z + HALF - 0.5) for s in snake_segments}
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food:
        destroy(food)
    food = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz) + Vec3(0, 0.1, 0),
        color=color.red, shader=lit_with_shadows_shader
    )
    food.food_grid = (fx, fz)


def init_game():
    global snake_segments, snake_direction, next_direction, food
    global score, game_over, move_timer, current_speed
    for s in snake_segments:
        destroy(s)
    if food:
        destroy(food)
    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = base_speed
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.visible = False

    start_x, start_z = 5, 10
    for i in range(3):
        seg = create_snake_segment(start_x - i, start_z, is_head=(i == 0))
        snake_segments.insert(0, seg)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.visible = True


def update_direction(key):
    global next_direction
    if game_over:
        return
    if key == 'up' or key == 'w':
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key == 'down' or key == 's':
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key == 'left' or key == 'a':
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key == 'right' or key == 'd':
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def input(key):
    if key == 'r':
        init_game()
        return
    update_direction(key)


def move_snake():
    global snake_direction, next_direction, score, current_speed

    snake_direction = next_direction
    dx, dz = snake_direction

    head = snake_segments[0]
    hx = int(round(head.x + HALF - 0.5)) + dx
    hz = int(round(head.z + HALF - 0.5)) + dz

    if hx < 0 or hx >= GRID_SIZE or hz < 0 or hz >= GRID_SIZE:
        end_game()
        return

    for i, s in enumerate(snake_segments):
        sx = int(round(s.x + HALF - 0.5))
        sz = int(round(s.z + HALF - 0.5))
        if sx == hx and sz == hz:
            if i < len(snake_segments) - 1:
                end_game()
                return

    new_head = create_snake_segment(hx, hz, is_head=True)
    snake_segments.insert(0, new_head)

    ate = False
    if food and hx == food.food_grid[0] and hz == food.food_grid[1]:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(min_speed, base_speed - score * speed_increment)
        speed_text.text = f'Speed: {score + 1}'

    if not ate:
        tail = snake_segments.pop()
        destroy(tail)

    for i, s in enumerate(snake_segments):
        gx = int(round(s.x + HALF - 0.5))
        gz = int(round(s.z + HALF - 0.5))
        s.position = grid_to_world(gx, gz)
        if i == 0:
            s.color = color.from_hex('#00cc44')
        else:
            t = min(i / 10.0, 1.0)
            r = int(0 + t * 0)
            g = int(170 - t * 60)
            b = int(51 - t * 20)
            s.color = color.rgb(r, g, b)

    if ate:
        spawn_food()


def update(dt):
    global move_timer
    if game_over:
        return
    move_timer += dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()


init_game()
app.run()
