from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(255, 200, 0)
snake_body_color = color.rgb(50, 180, 50)
food_color = color.rgb(220, 40, 40)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_color)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

camera.position = (0, 22, 18)
camera.look_at(Vec3(0, 0, 0))
camera.rotation = camera.rotation + Vec3(5, 0, 0)

Direction = namedtuple('Direction', 'x z')
UP = Direction(0, -1)
DOWN = Direction(0, 1)
LEFT = Direction(-1, 0)
RIGHT = Direction(1, 0)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

game_over = False
score = 0
speed = INITIAL_SPEED
move_timer = 0.0
snake = []
snake_entities = []
direction = RIGHT
next_direction = RIGHT
food_entity = None
food_pos = None

score_text = Text(text='Score: 0', position=(0, 0.92, 0),
                  origin=(0, 0), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.5, 0),
                      origin=(0, 0), scale=3, color=color.red,
                      font='Consolas')
restart_text = Text(text='', position=(0, 0.35, 0),
                    origin=(0, 0), scale=1.5, color=color.yellow,
                    font='Consolas')


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake)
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
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=grid_to_world(food_pos[0], food_pos[1]),
        color=food_color,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    food_entity.y = 0.4


def create_snake_segment(gx, gz, is_head=False):
    c = snake_head_color if is_head else snake_body_color
    s = CELL_SIZE * 0.9 if is_head else CELL_SIZE * 0.85
    e = Entity(
        model='cube',
        scale=(s, s, s),
        position=grid_to_world(gx, gz),
        color=c,
        shader=lit_with_shadows_shader,
        collider='box'
    )
    e.y = 0.5
    return e


def init_game():
    global snake, snake_entities, direction, next_direction
    global game_over, score, speed, move_timer, food_entity, food_pos

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    game_over = False
    score = 0
    speed = INITIAL_SPEED
    move_timer = 0.0
    direction = RIGHT
    next_direction = RIGHT

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake.append((gx, start_z))
        snake_entities.append(create_snake_segment(gx, start_z, is_head=(i == 0)))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        if game_over:
            init_game()
        return

    if game_over:
        return

    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = UP
    elif key in ('down arrow', 's'):
        new_dir = DOWN
    elif key in ('left arrow', 'a'):
        new_dir = LEFT
    elif key in ('right arrow', 'd'):
        new_dir = RIGHT

    if new_dir and new_dir != OPPOSITE[direction]:
        next_direction = new_dir


def update(input):
    global move_timer, direction, next_direction, score, speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0
    direction = next_direction

    head_x, head_z = snake[-1]
    new_x = head_x + direction.x
    new_z = head_z + direction.z

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if not ate:
        old = snake.pop(0)
        old_entity = snake_entities.pop(0)
        destroy(old_entity)

    snake.append((new_x, new_z))
    new_entity = create_snake_segment(new_x, new_z, is_head=True)
    snake_entities.append(new_entity)

    if len(snake_entities) > 1:
        prev = snake_entities[-2]
        prev.color = snake_body_color
        prev.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)
        spawn_food()


init_game()
app.run()
