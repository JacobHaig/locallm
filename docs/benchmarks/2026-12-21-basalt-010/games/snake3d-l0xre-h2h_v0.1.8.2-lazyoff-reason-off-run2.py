from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.color = color.rgb(30, 30, 30)
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation_x = 55
camera.rotation_y = 0

Direction = Entity()
Direction.value = Vec3(0, 0, 1)
NextDirection = Entity()
NextDirection.value = Vec3(0, 0, 1)

snake_body = []
snake_head = None
food = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
paused = False

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0.5, 0.5))
instructions_text = Text(text='Arrow Keys / WASD to move | R to restart', position=(-0.85, -0.45), scale=1.5, color=color.gray, origin=(-0.5, 0.5))

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.5, 0),
    texture='white_cube',
    color=color.rgb(34, 85, 34),
    collider='box'
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    line_h = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )
    line_v = Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 100, 100)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, collider='box'),
]


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def spawn_food():
    global food
    occupied = set((s.grid_x, s.grid_z) for s in snake_body)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    pos = random.choice(free_cells)
    if food:
        destroy(food)
    food = Entity(
        model='cube',
        scale=(0.8, 0.8, 0.8),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(255, 50, 50),
        texture='white_cube'
    )
    food.grid_x = pos[0]
    food.grid_z = pos[1]


def create_snake():
    global snake_body, snake_head
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_head = Entity(
        model='cube',
        scale=(0.9, 0.9, 0.9),
        position=grid_to_world(start_x, start_z),
        color=color.rgb(0, 200, 0),
        texture='white_cube'
    )
    snake_head.grid_x = start_x
    snake_head.grid_z = start_z
    snake_body = [snake_head]


def add_segment():
    last = snake_body[-1]
    seg = Entity(
        model='cube',
        scale=(0.85, 0.85, 0.85),
        position=last.position,
        color=color.rgb(0, 160, 0),
        texture='white_cube'
    )
    seg.grid_x = last.grid_x
    seg.grid_z = last.grid_z
    snake_body.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.color = color.red


def restart():
    global snake_body, snake_head, food, score, game_over, move_timer, current_speed
    global Direction, NextDirection

    for s in snake_body:
        destroy(s)
    if food:
        destroy(food)

    snake_body = []
    snake_head = None
    food = None
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    Direction.value = Vec3(0, 0, 1)
    NextDirection.value = Vec3(0, 0, 1)

    score_text.text = 'Score: 0'
    game_over_text.text = ''

    create_snake()
    spawn_food()


def check_collision_with_self(new_gx, new_gz):
    for s in snake_body:
        if s.grid_x == new_gx and s.grid_z == new_gz:
            return True
    return False


def check_wall(new_gx, new_gz):
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        return True
    return False


def check_food(new_gx, new_gz):
    global food, score, current_speed
    if food and food.grid_x == new_gx and food.grid_z == new_gz:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        add_segment()
        spawn_food()
        return True
    return False


def move_snake():
    global Direction, NextDirection

    Direction.value = NextDirection.value
    dx = int(Direction.value.x)
    dz = int(Direction.value.z)

    head = snake_body[0]
    new_gx = head.grid_x + dx
    new_gz = head.grid_z + dz

    if check_wall(new_gx, new_gz):
        end_game()
        return

    if check_collision_with_self(new_gx, new_gz):
        end_game()
        return

    ate = check_food(new_gx, new_gz)

    for i in range(len(snake_body) - 1, 0, -1):
        snake_body[i].grid_x = snake_body[i - 1].grid_x
        snake_body[i].grid_z = snake_body[i - 1].grid_z
        snake_body[i].position = grid_to_world(snake_body[i].grid_x, snake_body[i].grid_z)

    head.grid_x = new_gx
    head.grid_z = new_gz
    head.position = grid_to_world(new_gx, new_gz)


def input(key):
    global Direction, NextDirection

    if key == 'r':
        restart()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if Direction.value != Vec3(0, 0, -1):
            NextDirection.value = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if Direction.value != Vec3(0, 0, 1):
            NextDirection.value = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if Direction.value != Vec3(1, 0, 0):
            NextDirection.value = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if Direction.value != Vec3(-1, 0, 0):
            NextDirection.value = Vec3(1, 0, 0)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    if food:
        food.rotation_y += 90 * time.dt
        food.y = 0.5 + 0.1 * sin(time.time() * 3)


create_snake()
spawn_food()

app.run()
