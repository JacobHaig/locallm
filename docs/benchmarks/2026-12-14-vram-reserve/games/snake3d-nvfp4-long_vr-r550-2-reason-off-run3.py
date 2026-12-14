from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.004

Entity.default_shader = lit_with_shadows_shader

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction3d.up = Vec3(0, 1, 0)

Direction3d.forward = Vec3(0, 0, 1)
Direction3d.back = Vec3(0, 0, -1)
Direction3d.left = Vec3(-1, 0, 0)
Direction3d.right = Vec3(1, 0, 0)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = []
half = GRID_SIZE * CELL_SIZE / 2
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos), color=color.from_hex('#1a3a1a')
    ))
    grid_lines.append(Entity(
        model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.from_hex('#1a3a1a')
    ))

wall_thickness = 0.3
wall_height = 0.8
wall_color = color.from_hex('#8B4513')
wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]
walls = []
for pos, scl in wall_positions:
    walls.append(Entity(model='cube', position=pos, scale=scl, color=wall_color))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  color=color.white, scale=2, font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  color=color.gray, scale=1.5, font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      color=color.red, scale=4, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    color=color.orange, scale=2, font='Consolas', enabled=False)

snake_body = []
snake_direction = Direction3d.right
next_direction = Direction3d.right
food = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1
paused = False


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def spawn_food():
    global food
    occupied = set((s.x, s.y) for s in snake_body)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    fx, fy = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=grid_to_world(fx, fy),
                  color=color.red, texture='white_cube')
    food.y = 0.5


def create_snake():
    global snake_body
    start_x, start_y = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=grid_to_world(gx, start_y),
                     color=color.green, texture='white_cube')
        snake_body.append(seg)
    snake_body[0].color = color.from_hex('#00cc00')


def update_snake_colors():
    for i, seg in enumerate(snake_body):
        if i == 0:
            seg.color = color.from_hex('#00ee00')
            seg.scale = (0.95, 0.95, 0.95)
        else:
            t = i / max(len(snake_body), 1)
            g = int(180 - t * 80)
            seg.color = color.rgb(0, g, 0)
            seg.scale = (0.85 - t * 0.1, 0.85 - t * 0.1, 0.85 - t * 0.1)


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_body:
        seg.color = color.from_hex('#660000')


def restart_game():
    global snake_body, snake_direction, next_direction, food, score
    global game_over, move_timer, current_speed, speed_level
    global game_over_text, restart_text

    for seg in snake_body:
        destroy(seg)
    snake_body = []
    if food:
        destroy(food)
        food = None

    snake_direction = Direction3d.right
    next_direction = Direction3d.right
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1
    game_over_text.enabled = False
    restart_text.enabled = False

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'

    create_snake()
    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over, paused

    if key == 'r':
        restart_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction3d.down:
            next_direction = Direction3d.forward
    elif key in ('down arrow', 's'):
        if snake_direction != Direction3d.forward:
            next_direction = Direction3d.down
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction3d.right:
            next_direction = Direction3d.left
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction3d.left:
            next_direction = Direction3d.right


def update(input):
    global snake_direction, next_direction, move_timer, current_speed
    global score, speed_level, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_body[0]
    head_gx = int((head.x + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
    head_gy = int((head.z + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)

    new_gx = head_gx + int(snake_direction.x)
    new_gy = head_gy + int(snake_direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    for seg in snake_body:
        seg_gx = int((seg.x + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
        seg_gy = int((seg.z + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
        if seg_gx == new_gx and seg_gy == new_gy:
            end_game()
            return

    new_pos = grid_to_world(new_gx, new_gy)

    ate = False
    if food:
        food_gx = int((food.x + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
        food_gy = int((food.z + GRID_SIZE * CELL_SIZE / 2) / CELL_SIZE)
        if food_gx == new_gx and food_gy == new_gy:
            ate = True

    new_head = Entity(model='cube', scale=(0.95, 0.95, 0.95), position=new_pos,
                      color=color.from_hex('#00ee00'), texture='white_cube')
    snake_body.insert(0, new_head)

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        speed_level = score // 50 + 1
        speed_text.text = f'Speed: {speed_level}'
        current_speed = max(MIN_SPEED, BASE_SPEED - (speed_level - 1) * SPEED_INCREMENT)
        spawn_food()
    else:
        old = snake_body.pop()
        destroy(old)

    update_snake_colors()


create_snake()
spawn_food()

app.run()
