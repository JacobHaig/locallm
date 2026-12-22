from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.004

camera.position = (0, 28, 22)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
    color=color.rgb(34, 85, 34), texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    grid_lines.append(Entity(
        model='cube', scale=(GRID_SIZE, 0.01, 0.02),
        position=(GRID_SIZE / 2 - 0.5, 0.01, i - 0.5), color=color.rgba(255, 255, 255, 40)
    ))
    grid_lines.append(Entity(
        model='cube', scale=(0.02, 0.01, GRID_SIZE),
        position=(i - 0.5, 0.01, GRID_SIZE / 2 - 0.5), color=color.rgba(255, 255, 255, 40)
    ))

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
walls = [
    Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.3),
           position=(GRID_SIZE / 2 - 0.5, wall_h / 2, -1), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.3),
           position=(GRID_SIZE / 2 - 0.5, wall_h / 2, GRID_SIZE - 0.5 + 1), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE + 1),
           position=(-1, wall_h / 2, GRID_SIZE / 2 - 0.5), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE + 1),
           position=(GRID_SIZE - 0.5 + 1, wall_h / 2, GRID_SIZE / 2 - 0.5), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.orange,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0.5, 0.5), background=True)
instructions = Text(text='Arrow Keys / WASD to move\nR to restart',
                    position=(0.85, -0.42), scale=1.0, color=color.rgba(255, 255, 255, 180),
                    origin=(0.5, 0.5))

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
head_material = None
body_material = None


def create_snake_material():
    mat = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.rgb(0, 200, 50),
                shader=lit_with_shadows_shader, origin_y=-0.5)
    return mat


def spawn_food():
    global food
    occupied = set((s.x, s.z) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=(pos[0], 0.35, pos[1]),
        color=color.rgb(255, 50, 50), shader=lit_with_shadows_shader
    )
    food.animation_speed = 2
    food.animate_scale(0.85, duration=0.4, rotation_y=90)


def init_game():
    global snake_segments, direction, next_direction, food, score
    global game_over, move_timer, current_speed
    for s in snake_segments:
        destroy(s)
    if food:
        destroy(food)
    snake_segments = []
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube', scale=(0.9, 0.9, 0.9),
            position=(start_x - i, 0.45, start_z),
            color=color.lerp(color.rgb(0, 220, 80), color.rgb(0, 140, 50), i / 3),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    for s in snake_segments:
        s.color = color.rgb(150, 50, 50)


def update_snake():
    global direction, next_direction, score, current_speed, game_over

    if next_direction != (-direction[0], -direction[1]):
        direction = next_direction

    head = snake_segments[0]
    new_x = int(head.x) + direction[0]
    new_z = int(head.z) + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    new_pos = (new_x, new_z)
    for i, s in enumerate(snake_segments):
        if i < len(snake_segments) - 1 and int(s.x) == new_x and int(s.z) == new_z:
            end_game()
            return

    ate = False
    if food and int(food.x) == new_x and int(food.z) == new_z:
        ate = True

    new_head = Entity(
        model='cube', scale=(0.9, 0.9, 0.9),
        position=(new_x, 0.45, new_z),
        color=color.rgb(0, 255, 100), shader=lit_with_shadows_shader
    )
    snake_segments.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail)

    for i, s in enumerate(snake_segments):
        t = i / max(len(snake_segments) - 1, 1)
        s.color = color.lerp(color.rgb(0, 255, 100), color.rgb(0, 120, 50), t)


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            init_game()
        return
    if key in ('up arrow', 'w'):
        next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        next_direction = (1, 0)
    elif key == 'r':
        init_game()


def update(input):
    global move_timer, game_over
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        update_snake()


init_game()
app.run()
