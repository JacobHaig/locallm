from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 22, -14)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05, color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

wall_mat = color.from_hex('#5c3a1e')
wall_h = 0.6
for i in range(GRID_SIZE):
    pos = i - HALF + 0.5
    Entity(model='cube', scale=(1, wall_h, 0.3), position=(pos, wall_h / 2, -HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(1, wall_h, 0.3), position=(pos, wall_h / 2, HALF - 1), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE), position=(-HALF, wall_h / 2, pos - 0.5), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE), position=(HALF - 1, wall_h / 2, pos - 0.5), color=wall_mat, shader=lit_with_shadows_shader)

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            Entity(
                model='cube', scale=(0.95, 0.02, 0.95),
                position=(x - HALF + 0.5, 0.01, z - HALF + 0.5),
                color=color.from_hex('#3a6b33'),
                shader=lit_with_shadows_shader
            )

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

snake_body = []
snake_heads = []
food_entity = None
snake_cells = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.22
min_speed = 0.07
speed = base_speed
food_pos = None


def grid_to_world(gx, gz):
    return Vec3(gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def spawn_food():
    global food_entity, food_pos
    free = []
    occupied = set(snake_cells)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.8, 0.8, 0.8),
        position=grid_to_world(*food_pos),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


def add_snake_segment(gx, gz):
    global snake_body, snake_heads
    seg = Entity(
        model='cube', scale=(0.9, 0.9, 0.9),
        position=grid_to_world(gx, gz),
        color=color.from_hex('#00cc44'),
        shader=lit_with_shadows_shader
    )
    snake_body.append(seg)
    snake_heads.append(seg)


def init_game():
    global snake_body, snake_heads, snake_cells, direction, pending_direction
    global score, game_over, move_timer, speed, food_entity, food_pos
    global game_over_text, restart_text

    for e in snake_body:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_heads = []
    snake_cells = []
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    speed = base_speed
    food_entity = None
    food_pos = None

    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_cells.append((gx, start_z))
        add_snake_segment(gx, start_z)

    snake_body[0].color = color.from_hex('#00ff55')

    score_text.text = f'Score: {score}'
    spawn_food()


def set_direction(new_dir):
    global pending_direction
    opposite = (-direction[0], -direction[1])
    if new_dir != opposite:
        pending_direction = new_dir


def input(key):
    global direction, pending_direction, game_over

    if key in ('up arrow', 'w'):
        set_direction((0, 1))
    elif key in ('down arrow', 's'):
        set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        set_direction((1, 0))

    if key == 'r' and game_over:
        init_game()


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    if (gx, gz) in snake_cells:
        return True
    return False


def game_step():
    global direction, pending_direction, snake_cells, snake_body, snake_heads
    global score, game_over, speed, food_pos

    direction = pending_direction
    dx, dz = direction

    head = snake_cells[0]
    new_x = head[0] + dx
    new_z = head[1] + dz

    if check_collision(new_x, new_z):
        game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        return

    snake_cells.insert(0, (new_x, new_z))
    add_snake_segment(new_x, new_z)

    if (new_x, new_z) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        speed = max(min_speed, base_speed - score * 0.008)
        spawn_food()
    else:
        tail = snake_cells.pop()
        if snake_body:
            old = snake_body.pop(0)
            destroy(old)

    for i, seg in enumerate(snake_body):
        gx, gz = snake_cells[i]
        seg.x = gx - HALF + 0.5
        seg.z = gz - HALF + 0.5
        if i == 0:
            seg.color = color.from_hex('#00ff55')
        else:
            brightness = max(0.3, 1.0 - i * 0.02)
            seg.color = color.from_hex('#00cc44') * brightness


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0.0
        game_step()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
