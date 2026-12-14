from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
HALF = GRID * CELL / 2

# --- Scene ---
sky.color = color.rgb(20, 20, 40)

floor = Entity(
    model='cube', scale=(GRID * CELL, 0.1, GRID * CELL),
    y=-0.05, color=color.rgb(34, 85, 34),
    texture='white_cube', texture_scale=(GRID, GRID)
)

# Grid lines
for i in range(GRID + 1):
    pos = -HALF + i * CELL
    Entity(model='cube', scale=(0.02, 0.11, GRID * CELL), position=(pos, 0, 0), color=color.rgb(50, 120, 50))
    Entity(model='cube', scale=(GRID * CELL, 0.11, 0.02), position=(0, 0, pos), color=color.rgb(50, 120, 50))

# Walls
wall_color = color.rgb(100, 60, 30)
wall_h = 0.5
Entity(model='cube', scale=(GRID * CELL + 0.2, wall_h, 0.2), position=(0, wall_h / 2, -HALF - 0.1), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + 0.2, wall_h, 0.2), position=(0, wall_h / 2, HALF + 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.2), position=(-HALF - 0.1, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.2), position=(HALF + 0.1, wall_h / 2, 0), color=wall_color)

# Camera
Camera.position = (0, 22, 18)
Camera.rotation = (50, 0, 0)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.7, 0.45), scale=1.2, color=color.yellow, anchor='r')

# --- Game State ---
snake_color = color.rgb(0, 200, 0)
head_color = color.rgb(0, 255, 80)
food_color = color.rgb(255, 50, 50)

snake_segments = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.25
min_speed = 0.08
speed = base_speed
speed_increment = 0.005


def grid_to_world(gx, gz):
    x = gx * CELL - HALF + CELL / 2
    z = gz * CELL - HALF + CELL / 2
    return (x, 0.3, z)


def create_segment(gx, gz, is_head=False):
    e = Entity(
        model='cube', scale=(CELL * 0.9, CELL * 0.6, CELL * 0.9),
        position=grid_to_world(gx, gz),
        color=head_color if is_head else snake_color
    )
    return e


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = []
    for x in range(GRID):
        for z in range(GRID):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
        position=grid_to_world(*food_pos),
        color=food_color
    )
    food_entity.y = 0.35


def init_game():
    global snake_segments, snake_entities, direction, next_direction
    global score, game_over, move_timer, speed
    global food_entity, food_pos

    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake_segments.clear()

    if food_entity:
        destroy(food_entity)
        food_entity = None

    score = 0
    game_over = False
    move_timer = 0.0
    speed = base_speed
    direction = (1, 0)
    next_direction = (1, 0)

    start_x = GRID // 2
    start_z = GRID // 2

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))

    for i, seg in enumerate(snake_segments):
        e = create_segment(seg[0], seg[1], is_head=(i == 0))
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_snake_visuals():
    for i, e in enumerate(snake_entities):
        seg = snake_segments[i]
        e.position = grid_to_world(seg[0], seg[1])
        if i == 0:
            e.color = head_color
        else:
            t = i / max(len(snake_segments) - 1, 1)
            g = int(200 - 100 * t)
            e.color = color.rgb(0, g, 0)


def step():
    global direction, next_direction, score, speed, food_pos

    direction = next_direction
    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Wall collision
    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        end_game()
        return

    # Self collision
    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    # Food check
    if new_head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        speed = max(min_speed, base_speed - score * speed_increment)
        speed_text.text = f'Speed: {speed:.2f}s'
        # Add new segment entity
        e = create_segment(snake_segments[-1][0], snake_segments[-1][1])
        snake_entities.append(e)
        spawn_food()
    else:
        snake_segments.pop()
        if snake_entities:
            snake_entities.pop()

    update_snake_visuals()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0.0
        step()

    # Rotate food for visual flair
    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time * 3))


init_game()
app.run()
