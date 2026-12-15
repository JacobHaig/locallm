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
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity()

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
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
food = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=grid_to_world(gx, gz),
            color=color.rgb(0, 200, 50),
            texture='white_cube'
        )
        eye_l = Entity(model='sphere', scale=0.15, color=color.black, parent=seg, position=(-0.25, 0.15, 0.35))
        eye_r = Entity(model='sphere', scale=0.15, color=color.black, parent=seg, position=(0.25, 0.15, 0.35))
    else:
        seg = Entity(
            model='cube',
            scale=(0.8, 0.8, 0.8),
            position=grid_to_world(gx, gz),
            color=color.rgb(0, 160 + random.randint(0, 40), 30),
            texture='white_cube'
        )
    return seg


def spawn_food():
    global food
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        fx, fz = random.choice(free_cells)
        if food:
            destroy(food)
        food = Entity(
            model='cube',
            scale=0.7,
            position=grid_to_world(fx, fz),
            color=color.rgb(220, 30, 30),
            texture='white_cube'
        )
        food.rotation_y = 0
        food.grid_x = fx
        food.grid_z = fz


def reset_game():
    global snake_segments, direction, next_direction, score, game_over, current_speed, food, game_over_text, speed_text
    for seg in snake_segments:
        destroy(seg)
    if food:
        destroy(food)
    snake_segments = []
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = create_snake_segment(gx, start_z, is_head=(i == 0))
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)

    spawn_food()


def check_food_eaten():
    global score, food, current_speed
    head = snake_segments[0]
    if head.grid_x == food.grid_x and head.grid_z == food.grid_z:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}s'

        tail = snake_segments[-1]
        new_seg = create_snake_segment(tail.grid_x, tail.grid_z)
        new_seg.grid_x = tail.grid_x
        new_seg.grid_z = tail.grid_z
        snake_segments.append(new_seg)

        spawn_food()


def check_collision():
    head = snake_segments[0]
    if head.grid_x < 0 or head.grid_x >= GRID_SIZE or head.grid_z < 0 or head.grid_z >= GRID_SIZE:
        return True
    for i in range(1, len(snake_segments)):
        if head.grid_x == snake_segments[i].grid_x and head.grid_z == snake_segments[i].grid_z:
            return True
    return False


def game_over_screen():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.color = color.red
    for seg in snake_segments:
        tween_property(seg, 'color', color.rgb(150, 30, 30), 0.5)


def update(dt):
    global move_timer, direction, next_direction, game_over

    if game_over or paused:
        if food:
            food.rotation_y += 90 * dt
            food.y = 0.5 + 0.1 * sin(time.real_time * 3)
        return

    move_timer += dt
    if food:
        food.rotation_y += 180 * dt
        food.y = 0.5 + 0.15 * sin(time.real_time * 4)

    if move_timer >= current_speed:
        move_timer = 0
        direction = next_direction

        head = snake_segments[0]
        new_gx = head.grid_x + int(direction.x)
        new_gz = head.grid_z + int(direction.z)

        new_head = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=grid_to_world(new_gx, new_gz),
            color=color.rgb(0, 200, 50),
            texture='white_cube'
        )
        eye_l = Entity(model='sphere', scale=0.15, color=color.black, parent=new_head, position=(-0.25, 0.15, 0.35))
        eye_r = Entity(model='sphere', scale=0.15, color=color.black, parent=new_head, position=(0.25, 0.15, 0.35))
        new_head.grid_x = new_gx
        new_head.grid_z = new_gz

        old_head = snake_segments[0]
        old_head.color = color.rgb(0, 160 + random.randint(0, 40), 30)
        for child in list(old_head.children):
            destroy(child)

        snake_segments.insert(0, new_head)

        check_food_eaten()

        tail = snake_segments.pop()
        destroy(tail)

        if check_collision():
            game_over_screen()


def input(key):
    global next_direction, game_over

    if key == 'r':
        reset_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction.z != 1:
            next_direction = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if direction.z != -1:
            next_direction = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if direction.x != 1:
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction.x != -1:
            next_direction = Vec3(1, 0, 0)


reset_game()
app.run()
