from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.003
MIN_SPEED = 0.06

snake_segments = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = Vec3(0, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body = []
food_entity = None
score_text = None
game_over_text = None
direction_locked = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = []
half = GRID_SIZE * CELL_SIZE / 2
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a32')
    ))
    grid_lines.append(Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a32')
    ))

wall_color = color.from_hex('#8B4513')
wall_height = 0.5
wall_thickness = 0.3

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.5)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def world_to_grid(entity):
    gx = int(round(entity.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    gz = int(round(entity.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    return gx, gz


def is_occupied(pos):
    for seg in snake_segments:
        if seg.position == pos:
            return True
    return False


def spawn_food():
    global food_position, food_entity
    while True:
        gx = random.randint(0, GRID_SIZE - 1)
        gz = random.randint(0, GRID_SIZE - 1)
        pos = grid_to_world(gx, gz)
        if not is_occupied(pos):
            food_position = pos
            if food_entity:
                destroy(food_entity)
            food_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                position=food_position,
                color=color.red,
                shader=lit_with_shadows_shader
            )
            break


def create_snake():
    global snake_segments, snake_body
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    snake_body = []
    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_z)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=pos,
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
        snake_body.append((gx, start_z))


def update_score():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )


def show_game_over():
    global game_over_text
    if game_over_text:
        destroy(game_over_text)
    game_over_text = Text(
        text=f'GAME OVER!\nScore: {score}\n\nPress R to restart',
        position=(0, 0),
        anchorV='center',
        anchorH='center',
        scale=2.5,
        color=color.red,
        origin=(0, 0)
    )


def restart_game():
    global game_over, score, current_speed, move_timer, direction_locked
    global snake_direction, next_direction
    game_over = False
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0
    direction_locked = False
    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    create_snake()
    spawn_food()
    update_score()


def input(key):
    global snake_direction, next_direction, game_over, direction_locked

    if key == 'r':
        restart_game()
        return

    if game_over:
        return

    if direction_locked:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
            direction_locked = True
    elif key in ('down arrow', 's'):
        if snake_direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
            direction_locked = True
    elif key in ('left arrow', 'a'):
        if snake_direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
            direction_locked = True
    elif key in ('right arrow', 'd'):
        if snake_direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)
            direction_locked = True


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    for i in range(len(snake_body) - 1):
        if snake_body[i] == (gx, gz):
            return True
    return False


def move_snake():
    global snake_direction, next_direction, score, game_over
    global current_speed, direction_locked

    direction_locked = False
    snake_direction = next_direction

    head_gx, head_gz = snake_body[0]
    new_gx = head_gx + int(snake_direction.x)
    new_gz = head_gz + int(snake_direction.z)

    if check_collision(new_gx, new_gz):
        game_over = True
        show_game_over()
        return

    new_pos = grid_to_world(new_gx, new_gz)

    ate = (new_pos == food_position)

    if ate:
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        update_score()
        spawn_food()

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=new_pos,
        color=color.from_hex('#00ff55') if not ate else color.from_hex('#66ff99'),
        shader=lit_with_shadows_shader
    )

    snake_segments.insert(0, new_seg)
    snake_body.insert(0, (new_gx, new_gz))

    if not ate:
        removed = snake_segments.pop()
        snake_body.pop()
        destroy(removed)

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.from_hex('#00ff55')
        else:
            t = i / max(len(snake_segments), 1)
            r = 0
            g = int(200 - t * 100)
            b = int(50 - t * 30)
            seg.color = color.rgb(r, max(g, 50), max(b, 20))


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + abs(sin(time.time() * 3)) * 0.2


create_snake()
spawn_food()
update_score()

app.run()
