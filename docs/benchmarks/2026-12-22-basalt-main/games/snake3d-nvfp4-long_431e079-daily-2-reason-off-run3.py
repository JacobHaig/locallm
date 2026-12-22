from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=30, shadows=True)
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a32')
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a32')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.orange, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin='center', enabled=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
current_speed = SPEED_START
move_timer = 0
game_over = False
paused = False


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def create_snake_segment(position, is_head=False):
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=grid_to_world(*position),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        eye_l = Entity(parent=seg, model='sphere', scale=0.15,
                       position=(-0.2, 0.15, 0.3), color=color.black)
        eye_r = Entity(parent=seg, model='sphere', scale=0.15,
                       position=(0.2, 0.15, 0.3), color=color.black)
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
            position=grid_to_world(*position),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
    return seg


def spawn_food():
    global food_entity, food_position
    occupied = set((s.x, s.y) for s in snake_grid_positions)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_position),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.5


snake_grid_positions = []


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global current_speed, move_timer, game_over, food_entity
    global snake_grid_positions

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_grid_positions = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    current_speed = SPEED_START
    move_timer = 0
    game_over = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x
        gy = start_y - i
        snake_grid_positions.append((gx, gy))
        seg = create_snake_segment((gx, gy), is_head=(i == 0))
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_direction(new_dir):
    global next_direction
    opposite = (-snake_direction[0], -snake_direction[1])
    if new_dir != opposite:
        next_direction = new_dir


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        update_direction((0, 1))
    elif key in ('down arrow', 's'):
        update_direction((0, -1))
    elif key in ('left arrow', 'a'):
        update_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        update_direction((1, 0))


def update(input):
    global snake_direction, next_direction, score, current_speed
    global move_timer, game_over, food_position

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head_x, head_y = snake_grid_positions[0]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_grid_positions[1:]:
        end_game()
        return

    ate = (new_x == food_position[0] and new_y == food_position[1])

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, current_speed - SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.3f}s'

    snake_grid_positions.insert(0, (new_x, new_y))

    new_head = create_snake_segment((new_x, new_y), is_head=True)
    snake_segments.insert(0, new_head)

    if not ate:
        old_tail = snake_segments.pop()
        snake_grid_positions.pop()
        destroy(old_tail)
    else:
        spawn_food()

    for i, seg in enumerate(snake_segments):
        seg.position = grid_to_world(*snake_grid_positions[i])

    if food_entity:
        food_entity.position = grid_to_world(*food_position)
        food_entity.rotation.y += 90 * time.dt

init_game()

app.run()
