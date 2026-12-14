from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)

base_speed = 0.18
min_speed = 0.06
speed_increment = 0.004

direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
snake_body = []
snake_meshes = []
food_entity = None
food_pos = None
score = 0
game_over = False
current_speed = base_speed
move_timer = 0.0

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, offset),
        color=color.rgb(50, 130, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.rgb(50, 130, 50),
        parent=grid_lines
    )

wall_height = 0.6
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas')
restart_text = Text(text='', position=(0, -0.15), scale=1.8, color=color.yellow, origin=(0, 0),
                    font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.orange,
                  font='Consolas')


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


def create_snake_segment(gx, gz, is_head=False):
    c = SNAKE_HEAD_COLOR if is_head else SNAKE_COLOR
    s = 0.9 if is_head else 0.85
    e = Entity(
        model='cube',
        scale=(s, s, s),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    return e


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.8, 0.8, 0.8),
        position=grid_to_world(food_pos[0], food_pos[1]),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader,
        collider='box'
    )


def init_game():
    global snake_body, snake_meshes, direction, next_direction, score, game_over
    global current_speed, move_timer, food_entity, food_pos

    for m in snake_meshes:
        if m:
            destroy(m)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_meshes = []
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    current_speed = base_speed
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        snake_meshes.append(create_snake_segment(gx, start_z, is_head=(i == 0)))

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''
    speed_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def update():
    global direction, next_direction, score, game_over, current_speed, move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0.0

    direction = next_direction

    head_x, head_z = snake_body[0]
    new_x = head_x + int(direction.x)
    new_z = head_z + int(direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if not ate:
        old = snake_body.pop()
        old_idx = len(snake_body)
        if old_idx < len(snake_meshes):
            destroy(snake_meshes[old_idx])
            snake_meshes.pop()

    snake_body.insert(0, (new_x, new_z))

    head_mesh = create_snake_segment(new_x, new_z, is_head=True)
    snake_meshes.insert(0, head_mesh)

    if len(snake_meshes) > 1:
        old_head = snake_meshes[1]
        old_head.color = SNAKE_COLOR
        old_head.scale = (0.85, 0.85, 0.85)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(min_speed, base_speed - score * speed_increment)
        speed_text.text = f'Speed: {((base_speed - current_speed) / base_speed * 100):.0f}% faster'
        spawn_food()

    for i, (gx, gz) in enumerate(snake_body):
        if snake_meshes[i]:
            snake_meshes[i].position = grid_to_world(gx, gz)

    if food_entity:
        food_entity.y = 0.4 + abs(sin(time.time * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


init_game()
app.run()
