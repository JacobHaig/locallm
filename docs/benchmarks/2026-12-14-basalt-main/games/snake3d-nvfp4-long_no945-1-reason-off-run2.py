from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

snake_segments = []
snake_body_entities = []
food_entity = None
direction = Direction.right
next_direction = Direction.right
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
occupied = set()

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )

wall_thickness = 0.5
wall_height = 1.5
wall_color = color.from_hex('#8B4513')
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', position=(0, wall_height / 2 - 0.5, half + wall_thickness / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_height / 2 - 0.5, -half - wall_thickness / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half + wall_thickness / 2, wall_height / 2 - 0.5, 0),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half - wall_thickness / 2, wall_height / 2 - 0.5, 0),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow, anchor='center')


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def spawn_food():
    global food_entity, occupied
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        return
    pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(pos[0], pos[1]),
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def create_snake():
    global snake_segments, snake_body_entities, occupied
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [
        (start_x, start_z),
        (start_x - 1, start_z),
        (start_x - 2, start_z),
    ]
    occupied = set(snake_segments)
    snake_body_entities = []
    for i, seg in enumerate(snake_segments):
        if i == 0:
            col = color.from_hex('#00cc00')
        else:
            col = color.from_hex('#009900')
        e = Entity(
            model='cube',
            position=grid_to_world(seg[0], seg[1]),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=col,
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)


def reset_game():
    global direction, next_direction, score, game_over, move_timer, current_speed
    global snake_segments, snake_body_entities, food_entity, occupied

    for e in snake_body_entities:
        destroy(e)
    snake_body_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = Direction.right
    next_direction = Direction.right
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    create_snake()
    spawn_food()


def check_collision(gx, gz):
    if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
        return True
    return False


def update(delta_time):
    global direction, next_direction, score, game_over, move_timer, current_speed
    global snake_segments, snake_body_entities, food_entity, occupied

    if game_over:
        return

    move_timer += delta_time
    if move_timer < current_speed:
        return

    move_timer = 0.0

    direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + direction.x, head[2] + direction.z)

    if check_collision(new_head[0], new_head[1]):
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    if new_head in occupied and new_head != food_entity.food_pos:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    snake_segments.insert(0, new_head)
    occupied.add(new_head)

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)

    if not ate:
        tail = snake_segments.pop()
        occupied.discard(tail)

    for i, e in enumerate(snake_body_entities):
        if i < len(snake_segments):
            e.position = grid_to_world(snake_segments[i][0], snake_segments[i][1])

    if ate:
        seg = snake_segments[-1]
        e = Entity(
            model='cube',
            position=grid_to_world(seg[0], seg[1]),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.from_hex('#009900'),
            shader=lit_with_shadows_shader
        )
        snake_body_entities.append(e)
        spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        reset_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != Direction.down:
            next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if direction != Direction.up:
            next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if direction != Direction.right:
            next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if direction != Direction.left:
            next_direction = Direction.right


create_snake()
spawn_food()

app.run()
