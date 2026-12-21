from ursina import *
import random

GRID_SIZE = 20
START_SPEED = 0.28
MIN_SPEED = 0.09
SPEED_STEP = 0.008

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False
window.fps_counter.enabled = False

# --- Camera ---
camera.position = (0, 20, -18)
camera.rotation = (50, 0, 0)
camera.fov = 55

# --- Board ---
floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.rgb(35, 55, 35))

half = GRID_SIZE / 2
wall_color = color.rgb(90, 90, 130)
walls = [
    Entity(model='cube', scale=(GRID_SIZE + 1, 0.8, 0.5), origin_y=0, position=(0, 0, -half - 0.5), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE + 1, 0.8, 0.5), origin_y=0, position=(0, 0, half), color=wall_color),
    Entity(model='cube', scale=(0.5, 0.8, GRID_SIZE + 1), origin_y=0, position=(-half - 0.5, 0, 0), color=wall_color),
    Entity(model='cube', scale=(0.5, 0.8, GRID_SIZE + 1), origin_y=0, position=(half, 0, 0), color=wall_color),
]

# --- UI ---
score_text = Text('', position=(-0.85, 0.45), origin=(0, 0), scale=1.6, color=color.white)
game_over_text = Text('GAME OVER\nPress R to restart', position=(0, 0), origin=(0, 0),
                      scale=2, color=color.red, visible=False)
title_text = Text('Snake 3D - Arrows / WASD to steer', position=(0.85, 0.45),
                  origin=(1, 0), scale=1.2, color=color.gray)

# --- Game state ---
snake = []            # list of (x, z) grid cells, head first
body_entities = []    # parallel list of cube entities
direction = Vec3(0, 0, 1)
pending_direction = direction
move_timer = 0.0
move_speed = START_SPEED
score = 0
game_over = False

food = Entity(model='cube', scale=0.8, color=color.yellow, y=0.5)


def cell_to_world(cx, cz):
    off = (GRID_SIZE - 1) / 2.0
    return Vec3(cx - off, 0.5, cz - off)


def spawn_food():
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in snake]
    if not free:
        return
    cx, cz = random.choice(free)
    food.position = cell_to_world(cx, cz)
    food.y = 0.5


def reset_game():
    global snake, body_entities, direction, pending_direction
    global move_timer, move_speed, score, game_over

    for e in body_entities:
        destroy(e)
    snake = []
    body_entities = []
    cx, cz = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        cell = (cx, cz - i)
        snake.append(cell)
        e = Entity(model='cube', scale=0.95, y=0.5,
                   color=color.lerp(color.green, color.dark_green, i / 3.0),
                   position=cell_to_world(cell[0], cell[1]))
        body_entities.append(e)

    head = body_entities[0]
    head.color = color.rgb(150, 255, 120)
    head.scale = 1.05

    direction = Vec3(0, 0, 1)
    pending_direction = direction
    move_timer = 0.0
    move_speed = START_SPEED
    score = 0
    game_over = False
    game_over_text.visible = False
    spawn_food()
    update_score()


def update_score():
    score_text.text = f'Score: {score}'


def end_game():
    global game_over
    game_over = True
    game_over_text.visible = True


def step():
    global direction, pending_direction, move_speed, score

    direction = pending_direction
    hx, hz = snake[0]
    nx, nz = hx + int(direction.x), hz + int(direction.z)

    # wall collision
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    # self collision (tail cell will move away unless growing, so exclude it)
    check_cells = snake[:-1] if (nx, nz) != (food.x_rounded() if False else -1, -1) else snake
    tail = snake[-1]
    growing = False
    fx = round(food.position.x + (GRID_SIZE - 1) / 2.0)
    fz = round(food.position.z + (GRID_SIZE - 1) / 2.0)
    growing = (nx == fx and nz == fz)
    body_cells = snake if growing else snake[:-1]
    if (nx, nz) in body_cells:
        end_game()
        return

    # add new head
    snake.insert(0, (nx, nz))
    new_seg = Entity(model='cube', scale=1.05, y=0.5, color=color.rgb(150, 255, 120),
                     position=cell_to_world(nx, nz))
    body_entities.insert(0, new_seg)

    # recolor previous head
    if len(body_entities) > 1:
        body_entities[1].color = color.green
        body_entities[1].scale = 0.95

    if growing:
        score += 1
        move_speed = max(MIN_SPEED, move_speed - SPEED_STEP)
        update_score()
        spawn_food()
    else:
        tail_entity = body_entities.pop()
        destroy(tail_entity)
        snake.pop()


def update():
    global move_timer
    if game_over:
        return
    move_timer -= time.dt
    if move_timer <= 0:
        move_timer = move_speed
        step()


def set_direction(new_dir):
    global pending_direction
    # block 180-degree reversal
    if new_dir.x == -direction.x and new_dir.z == -direction.z:
        return
    if new_dir.x == 0 and new_dir.z == 0:
        return
    pending_direction = new_dir


def input(key):
    if key in ('up arrow', 'w'):
        set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        reset_game()


reset_game()
app.run()
