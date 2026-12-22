from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene ---
sky.color = color.rgb(25, 25, 50)
camera.position = (0, 28, 22)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

# --- Board ---
floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05, color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(0.04, 0.12, GRID_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE, 0.12, 0.04),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(80, 60, 40)
wall_h = 0.6
for x, z, sx, sz in [
    (0, -HALF - 0.25, GRID_SIZE + 1, 0.5),
    (0, HALF + 0.25, GRID_SIZE + 1, 0.5),
    (-HALF - 0.25, 0, 0.5, GRID_SIZE + 1),
    (HALF + 0.25, 0, 0.5, GRID_SIZE + 1),
]:
    Entity(model='cube', scale=(sx, wall_h, sz),
           position=(x, wall_h / 2, z), color=wall_color,
           shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=2, color=color.gold, font='VeraMono.ttf')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  scale=1.5, color=color.azure, font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), font='VeraMono.ttf')

# --- Game State ---
snake_segments = []
snake_models = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.25
speed = base_speed
speed_increment = 0.008
min_speed = 0.08


def grid_to_world(gx, gz):
    return (gx - HALF + CELL_SIZE / 2, 0.4, gz - HALF + CELL_SIZE / 2)


def spawn_food():
    global food
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                  position=grid_to_world(pos[0], pos[1]),
                  color=color.red, shader=lit_with_shadows_shader)
    food.y = 0.4
    food.food_pos = pos


def add_segment(gx, gz):
    seg = Entity(model='cube', scale=(0.9, 0.8, 0.9),
                 position=grid_to_world(gx, gz),
                 color=color.rgb(0, 180, 0), shader=lit_with_shadows_shader)
    seg.y = 0.4
    snake_models.append(seg)


def init_game():
    global snake_segments, snake_models, direction, next_direction
    global food, score, game_over, move_timer, speed

    for m in snake_models:
        destroy(m)
    snake_models.clear()
    snake_segments.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    speed = base_speed

    for i in range(3):
        gx = start_x - i
        snake_segments.append((gx, start_z))
        add_segment(gx, start_z)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    for m in snake_models:
        m.color = color.rgb(150, 30, 30)


def step():
    global direction, next_direction, score, speed, food

    direction = next_direction
    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Wall collision
    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    # Self collision
    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)
    add_segment(new_head[0], new_head[1])

    # Eat food
    if new_head == (food.x_pos if hasattr(food, 'x_pos') else None,):
        pass

    ate = False
    if new_head == food.food_pos:
        score += 1
        ate = True
        score_text.text = f'Score: {score}'
        speed = max(min_speed, base_speed - score * speed_increment)
        speed_text.text = f'Speed: {score + 1}'
        spawn_food()

    if not ate:
        snake_segments.pop()
        if snake_models:
            destroy(snake_models.pop())

    # Update positions
    for i, seg in enumerate(snake_segments):
        if i < len(snake_models):
            snake_models[i].position = grid_to_world(seg[0], seg[1])

    # Head color
    if snake_models:
        snake_models[0].color = color.rgb(0, 220, 0)
        if len(snake_models) > 1:
            for i in range(1, len(snake_models)):
                t = i / max(len(snake_models), 1)
                g = int(180 - 60 * t)
                snake_models[i].color = color.rgb(0, g, 0)


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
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


def update(input_dt):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed:
        move_timer -= speed
        step()

    # Rotate food for visual flair
    if food and not game_over:
        food.rotation_y += 90 * time.dt
        food.y = 0.4 + 0.15 * abs(sin(time.time() * 3))


init_game()
app.run()
