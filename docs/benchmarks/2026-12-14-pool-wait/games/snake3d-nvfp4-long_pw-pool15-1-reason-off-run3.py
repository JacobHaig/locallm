from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
Sky(0.15, 0.15, 0.25)

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE), y=-0.05,
    color=color.from_hex('#2a2a3a'), shader=lit_with_shadows_shader
)

for i in range(GRID_SIZE + 1):
    pos = -HALF + i
    Entity(model='cube', scale=(0.04, 0.02, GRID_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#3a3a4a'))
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.04),
           position=(0, 0.01, pos), color=color.from_hex('#3a3a4a'))

for gx, gz in [(-HALF, -HALF), (-HALF, HALF), (HALF, -HALF), (HALF, HALF)]:
    Entity(model='cube', scale=(0.3, 0.5, 0.3),
           position=(gx, 0.25, gz), color=color.from_hex('#555577'),
           shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.gold, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38),
                  scale=1.0, color=color.azure, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.05),
                    scale=1.5, color=color.white, origin='center', enabled=False)
title_text = Text(text='3D SNAKE', position=(0, 0.45), scale=2,
                  color=color.lime, origin='center')

snake_segments = []
direction = (1, 0)
pending_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.22
min_speed = 0.07
speed = base_speed
paused = False


def grid_to_world(gx, gz):
    return (gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def occupied_cells():
    return {(s.grid_x, s.grid_z) for s in snake_segments}


def spawn_food():
    global food
    occ = occupied_cells()
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occ]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food:
        destroy(food)
    wx, wy, wz = grid_to_world(fx, fz)
    food = Entity(model='sphere', scale=0.55, position=(wx, 0.55, wz),
                  color=color.red, shader=lit_with_shadows_shader)
    food.grid_x = fx
    food.grid_z = fz


def create_snake():
    global snake_segments
    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        wx, wy, wz = grid_to_world(gx, start_z)
        seg = Entity(model='cube', scale=0.9, position=(wx, wy, wz),
                     color=color.from_hex('#00cc44'),
                     shader=lit_with_shadows_shader)
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)
    snake_segments[0].color = color.from_hex('#00ff55')
    snake_segments[0].scale = (0.95, 0.95, 0.95)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.from_hex('#882222')


def restart():
    global snake_segments, direction, pending_direction, food, score
    global game_over, move_timer, speed
    for seg in snake_segments:
        destroy(seg)
    if food:
        destroy(food)
    snake_segments = []
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    speed = base_speed
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


def update_speed_display():
    level = int((base_speed - speed) / (base_speed - min_speed) * 10) + 1
    speed_text.text = f'Speed: {level}'


def step():
    global direction, pending_direction, score, food, speed

    direction = pending_direction
    head = snake_segments[0]
    nx = head.grid_x + direction[0]
    nz = head.grid_z + direction[1]

    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    occ = occupied_cells()
    if (nx, nz) in occ:
        end_game()
        return

    wx, wy, wz = grid_to_world(nx, nz)

    tail = snake_segments[-1]
    tail_gx, tail_gz = tail.grid_x, tail.grid_z
    eating = food and nx == food.grid_x and nz == food.grid_z

    if not eating:
        destroy(tail)
        snake_segments.pop()

    new_seg = Entity(model='cube', scale=0.9, position=(wx, wy, wz),
                     color=color.from_hex('#00cc44'),
                     shader=lit_with_shadows_shader)
    new_seg.grid_x = nx
    new_seg.grid_z = nz
    snake_segments.insert(0, new_seg)

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.from_hex('#00ff55')
            seg.scale = (0.95, 0.95, 0.95)
        else:
            t = i / max(len(snake_segments) - 1, 1)
            r = int(0 + t * 30)
            g = int(200 - t * 100)
            b = int(60 - t * 30)
            seg.color = color.rgb(r, g, b)
            s = 0.9 - t * 0.15
            seg.scale = (s, s, s)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        speed = max(min_speed, base_speed - score * 0.008)
        update_speed_display()
        spawn_food()


def input(key):
    global direction, pending_direction

    if game_over:
        if key == 'r':
            restart()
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


def update(dt):
    global move_timer

    if game_over:
        if food:
            food.rotation_y += time.dt * 90
        return

    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.55 + 0.15 * sin(time.time() * 3)

    move_timer += dt
    if move_timer >= speed:
        move_timer -= speed
        step()


create_snake()
spawn_food()

app.run()
