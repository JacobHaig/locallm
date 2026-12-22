from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT,
}

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

sky.color = color.rgb(30, 30, 50)

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.25),
           position=(0, wall_height / 2, -half - 0.125), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.25),
           position=(0, wall_height / 2, half + 0.125), color=wall_color),
    Entity(model='cube', scale=(0.25, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
           position=(-half - 0.125, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.25, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
           position=(half + 0.125, wall_height / 2, 0), color=wall_color),
]

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(
        model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.rgb(50, 100, 50)))
    grid_lines.append(Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos), color=color.rgb(50, 100, 50)))

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red)
restart_text = Text(text='', position=(0, -0.08), origin='center',
                    scale=2, color=color.yellow)

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
snake_body_material = color.rgb(0, 200, 0)
snake_head_material = color.rgb(0, 255, 80)


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.35, wz)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_y)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=pos,
            color=snake_head_material if i == 0 else snake_body_material,
        )
        snake_segments.append(seg)


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
    occupied = set()
    for seg in snake_segments:
        gx = int(round(seg.position.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gy = int(round(seg.position.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        occupied.add((gx, gy))

    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    pos = grid_to_world(food_position[0], food_position[1])
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(pos.x, 0.35, pos.z),
        color=color.rgb(255, 50, 50),
    )


def get_grid_pos(entity):
    gx = int(round(entity.position.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    gy = int(round(entity.position.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
    return gx, gy


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def restart_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed
    global food_entity, food_position

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'

    create_snake()
    spawn_food()


def move_snake():
    global snake_direction, next_direction, score, current_speed

    snake_direction = next_direction

    head = snake_segments[0]
    hx, hy = get_grid_pos(head)

    new_x = hx + int(snake_direction.x)
    new_y = hy + int(snake_direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    new_grid_pos = (new_x, new_y)

    snake_grid_positions = set()
    for seg in snake_segments:
        snake_grid_positions.add(get_grid_pos(seg))

    if new_grid_pos in snake_grid_positions:
        end_game()
        return

    old_positions = []
    for seg in snake_segments:
        old_positions.append(seg.position.copy())

    new_head_pos = grid_to_world(new_x, new_y)

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].position = old_positions[i - 1]

    snake_segments[0].position = new_head_pos

    if food_position and new_grid_pos == food_position:
        score += 1
        score_text.text = f'Score: {score}'

        current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        speed_text.text = f'Speed: {current_speed / BASE_SPEED:.1f}x'

        last_seg = snake_segments[-1]
        gx, gy = get_grid_pos(last_seg)
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=last_seg.position.copy(),
            color=snake_body_material,
        )
        snake_segments.append(new_seg)

        spawn_food()

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = snake_head_material
        else:
            t = i / max(len(snake_segments) - 1, 1)
            r = int(0 + t * 0)
            g = int(200 - t * 80)
            b = int(0 + t * 0)
            seg.color = color.rgb(r, g, b)


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if snake_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if snake_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if snake_direction != LEFT:
            next_direction = RIGHT


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    interval = 1.0 / current_speed

    if move_timer >= interval:
        move_timer -= interval
        move_snake()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


create_snake()
spawn_food()

app.run()
