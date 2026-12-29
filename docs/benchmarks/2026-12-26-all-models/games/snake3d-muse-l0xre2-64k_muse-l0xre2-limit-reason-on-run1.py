from ursina import *
import random


GRID_SIZE = 20
BASE_INTERVAL = 0.35
MIN_INTERVAL = 0.12

snake_positions = []
snake_segments = []
food_position = None
food_entity = None

direction = (1, 0)
next_direction = (1, 0)
score = 0
step_interval = BASE_INTERVAL
move_timer = 0.0
game_over = False

score_text = None
game_over_text = None
info_text = None


def world_pos(x, y):
    return (x - GRID_SIZE / 2 + 0.5, 0.5, y - GRID_SIZE / 2 + 0.5)


def create_segment(pos, is_head=False):
    e = Entity(
        model='cube',
        position=world_pos(*pos),
        scale=0.9,
        color=color.lime if is_head else color.green,
        collider='box',
    )
    return e


def spawn_food():
    global food_position, food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None

    free_cells = [
        (x, y)
        for x in range(GRID_SIZE)
        for y in range(GRID_SIZE)
        if (x, y) not in snake_positions
    ]
    if not free_cells:
        return

    food_position = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        position=world_pos(*food_position),
        scale=0.75,
        color=color.red,
        collider='box',
    )


def reset_game():
    global snake_positions, snake_segments, direction, next_direction
    global score, step_interval, move_timer, game_over, food_position, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    score = 0
    step_interval = BASE_INTERVAL
    move_timer = 0.0
    game_over = False
    direction = (1, 0)
    next_direction = (1, 0)

    snake_positions = [(10, 10), (9, 10), (8, 10)]
    for i, pos in enumerate(snake_positions):
        snake_segments.append(create_segment(pos, is_head=(i == 0)))

    spawn_food()

    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    info_text.text = 'Arrow keys / WASD to move   •   R to restart'


def move_snake():
    global direction, score, step_interval, game_over

    direction = next_direction
    head_x, head_y = snake_positions[0]
    new_head = (head_x + direction[0], head_y + direction[1])

    # Wall collision
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over = True
        game_over_text.text = f'GAME OVER!\nFinal Score: {score}\nPress R to restart'
        return

    will_eat = (new_head == food_position)

    # Self collision (tail moves away when not eating)
    body_to_check = snake_positions if will_eat else snake_positions[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = f'GAME OVER!\nFinal Score: {score}\nPress R to restart'
        return

    snake_positions.insert(0, new_head)

    if will_eat:
        score += 1
        step_interval = max(MIN_INTERVAL, BASE_INTERVAL - score * 0.012)
        score_text.text = f'Score: {score}'
        snake_segments.append(create_segment(new_head))
        spawn_food()
    else:
        snake_positions.pop()

    # Sync visuals to positions
    for i, pos in enumerate(snake_positions):
        if i < len(snake_segments):
            snake_segments[i].position = world_pos(*pos)
            snake_segments[i].color = color.lime if i == 0 else color.green


def set_direction(new_dir):
    global next_direction
    # Prevent reversing into itself
    if new_dir[0] == -direction[0] and new_dir[1] == -direction[1]:
        return
    if new_dir != direction and new_dir != (-direction[0], -direction[1]):
        next_direction = new_dir
    else:
        next_direction = new_dir


def input(key):
    global game_over
    k = key.lower()

    if k == 'r' and game_over:
        reset_game()
        return
    if game_over:
        return

    if k in ('up', 'w'):
        set_direction((0, 1))
    elif k in ('down', 's'):
        set_direction((0, -1))
    elif k in ('left', 'a'):
        set_direction((-1, 0))
    elif k in ('right', 'd'):
        set_direction((1, 0))


def update():
    global move_timer

    if food_entity:
        food_entity.rotation.y += time.dt * 90
        food_entity.y = 0.5 + 0.08 * __import__('math').sin(time.time * 4)

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= step_interval:
        move_timer = 0
        move_snake()


# Setup
app = Ursina()

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = True
window.fps_counter.enabled = True

# Camera looking down at an angle
camera.position = (0, 24, 14)
camera.look_at((0, 0, 0))
camera.fov = 55

# Floor
floor = Entity(
    model='cube',
    position=(0, -0.25, 0),
    scale=(GRID_SIZE + 2, 0.5, GRID_SIZE + 2),
    color=color.dark_gray,
    collider='box',
)

# Border walls
wall_height = 1.0
wall_thickness = 1.0
offset = GRID_SIZE / 2 + wall_thickness / 2

for pos, scale in [
    ((0, wall_height / 2, -offset), (GRID_SIZE + 2 * wall_thickness, wall_height, wall_thickness)),
    ((0, wall_height / 2, offset), (GRID_SIZE + 2 * wall_thickness, wall_height, wall_thickness)),
    ((-offset, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE)),
    ((offset, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE)),
]:
    Entity(
        model='cube',
        position=pos,
        scale=scale,
        color=color.red.darkened(0.3),
        collider='box',
    )

# Checkerboard grid tiles
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        tile_color = color.light_gray if (x + y) % 2 == 0 else color.gray
        Entity(
            model='cube',
            position=(x - GRID_SIZE / 2 + 0.5, 0.02, y - GRID_SIZE / 2 + 0.5),
            scale=(0.96, 0.04, 0.96),
            color=tile_color,
        )

# Lighting
sun = DirectionalLight()
sun.look_at((0, -1, 0))
AmbientLight(color.rgba(255, 255, 255, 0.4))

# HUD
score_text = Text(
    text='Score: 0',
    position=(0.5, 0.92),
    parent=camera.ui,
    scale=2,
    color=color.white,
    align='center',
)

info_text = Text(
    text='',
    position=(0.5, 0.06),
    parent=camera.ui,
    scale=1.2,
    color=color.white,
    align='center',
)

game_over_text = Text(
    text='',
    position=(0.5, 0.5),
    parent=camera.ui,
    scale=3,
    color=color.red,
    align='center',
)

reset_game()

app.run()
