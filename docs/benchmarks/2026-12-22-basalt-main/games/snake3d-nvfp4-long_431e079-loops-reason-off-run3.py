from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

Entity.model = Model
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.5, 0), color=color.from_hex('#2d5a27'),
    texture_scale=(GRID_SIZE, GRID_SIZE), texture='white_cube'
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#3a7a33'), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03),
           position=(0, 0.01, pos), color=color.from_hex('#3a7a33'), parent=grid_lines)

wall_mat = color.from_hex('#8B4513')
wall_h = 1.0
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5),
       position=(0, wall_h / 2 - 0.5, half + 0.25), color=wall_mat)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5),
       position=(0, wall_h / 2 - 0.5, -half - 0.25), color=wall_mat)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE * CELL_SIZE + 1),
       position=(half + 0.25, wall_h / 2 - 0.5, 0), color=wall_mat)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE * CELL_SIZE + 1),
       position=(-half - 0.25, wall_h / 2 - 0.5, 0), color=wall_mat)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.25, wz)


def create_snake_segment(gx, gz, is_head=False):
    seg = Entity(
        model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.5, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=color.from_hex('#00cc44') if is_head else color.from_hex('#00aa33'),
        collider='box'
    )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s.x, s.z) for s in snake_grid)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_pos),
        color=color.red,
        collider='box'
    )


def init_game():
    global snake_segments, snake_grid, snake_direction, next_direction
    global score, game_over, move_timer, current_speed
    global food_entity, food_pos, game_over_text

    for s in snake_segments:
        destroy(s)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_grid = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gx, gz = start_x, start_z - i
        snake_grid.append((gx, gz))
        seg = create_snake_segment(gx, gz, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False


snake_grid = []
init_game()


def end_game():
    global game_over, game_over_text
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update():
    global move_timer, current_speed, snake_direction, next_direction
    global score, game_over, food_pos, speed_text

    if held_keys['r']:
        init_game()
        return

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0

    snake_direction = next_direction
    head = snake_grid[0]
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in snake_grid[1:]:
        end_game()
        return

    snake_grid.insert(0, new_head)
    new_seg = create_snake_segment(new_head[0], new_head[1], is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        snake_segments[-1].color = color.from_hex('#00aa33')
    snake_segments[0].color = color.from_hex('#00ff55')

    if new_head == food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()
    else:
        tail = snake_grid.pop()
        if snake_segments:
            destroy(snake_segments.pop())

    for i, seg in enumerate(snake_segments):
        seg.position = grid_to_world(snake_grid[i][0], snake_grid[i][1])

    if food_entity:
        food_entity.y = 0.25 + abs(sin(time.time() * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


def input(key):
    global next_direction
    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


app.run()
