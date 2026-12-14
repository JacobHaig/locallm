from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 120, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_color)

wall_color = color.rgb(100, 60, 30)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  scale=1.2, color=color.gray)

game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1),
                    scale=1.5, color=color.yellow, origin=(0, 0), enabled=False)

snake_body = []
snake_head = None
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    wx, wz = grid_to_world(fx, fz)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.4, wz),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_body, snake_head, direction, next_direction, score
    global game_over, move_timer, current_speed, speed_level, occupied
    global food_entity, game_over_text, restart_text

    for e in snake_body:
        destroy(e)
    snake_body.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None

    occupied.clear()
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1

    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        wx, wz = grid_to_world(start_x, gz)
        seg = Entity(
            model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.45, wz),
            color=color.rgb(40, 180, 40),
            shader=lit_with_shadows_shader
        )
        snake_body.append(seg)
        occupied.add((start_x, gz))

    snake_head = snake_body[0]
    snake_head.color = color.rgb(20, 140, 20)

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    if food_entity:
        destroy(food_entity)
        food_entity = None


def update():
    global direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    direction = next_direction

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    head_x = int((snake_head.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5)
    head_z = int((snake_head.z - 5) / CELL_SIZE + GRID_SIZE / 2 - 0.5)

    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in occupied:
        end_game()
        return

    ate = False
    if food_entity:
        fw = grid_to_world(new_x, new_z)
        if abs(snake_head.x - fw[0]) < 0.1 and abs(snake_head.z - fw[1]) < 0.1:
            ate = True

    if not ate:
        tail = snake_body[-1]
        occupied.discard((int((tail.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                          int((tail.z - 5) / CELL_SIZE + GRID_SIZE / 2 - 0.5)))
        destroy(tail)
        snake_body.pop()

    wx, wz = grid_to_world(new_x, new_z)
    new_seg = Entity(
        model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=(wx, CELL_SIZE * 0.45, wz),
        color=color.rgb(40, 180, 40),
        shader=lit_with_shadows_shader
    )
    snake_body.insert(0, new_seg)
    snake_head = new_seg
    occupied.add((new_x, new_z))

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        speed_level = score // 50 + 1
        current_speed = max(MIN_SPEED, BASE_SPEED - (speed_level - 1) * SPEED_INCREMENT)
        speed_text.text = f'Speed: {speed_level}'
        spawn_food()

    if food_entity:
        food_entity.y = CELL_SIZE * 0.4 + abs(sin(time.real_time * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
