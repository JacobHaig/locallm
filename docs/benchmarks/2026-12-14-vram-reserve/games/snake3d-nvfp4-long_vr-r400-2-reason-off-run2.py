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
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        parent=grid_lines,
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        model='cube',
        parent=grid_lines,
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 100, 100)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.3, z)


def spawn_food():
    global food
    occupied = set((s.x, s.z) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if free:
        fx, fz = random.choice(free)
        if food:
            destroy(food)
        food = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=grid_to_world(fx, fz),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        food.grid_pos = (fx, fz)


def init_game():
    global snake_segments, direction, next_direction, food, score
    global game_over, move_timer, current_speed

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(0.9, 0.6, 0.9),
            position=grid_to_world(start_x - i, start_z),
            color=color.green,
            shader=lit_with_shadows_shader
        )
        seg.x = start_x - i
        seg.z = start_z
        snake_segments.append(seg)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for s in snake_segments:
        s.color = color.rgb(150, 50, 50)


def step():
    global direction, next_direction, score, current_speed

    direction = next_direction
    head = snake_segments[0]
    new_x = head.x + direction[0]
    new_z = head.z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.x == new_x and seg.z == new_z:
            end_game()
            return

    snake_segments.insert(0, Entity(
        model='cube',
        scale=(0.9, 0.6, 0.9),
        position=grid_to_world(new_x, new_z),
        color=color.green,
        shader=lit_with_shadows_shader
    ))
    snake_segments[0].x = new_x
    snake_segments[0].z = new_z

    if food and new_x == food.grid_pos[0] and new_z == food.grid_pos[1]:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        destroy(food)
        food = None
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail)

    for i, seg in enumerate(snake_segments):
        seg.position = grid_to_world(seg.x, seg.z)
        if i == 0:
            seg.color = color.rgb(0, 200, 0)
        else:
            shade = max(0, 200 - i * 5)
            seg.color = color.rgb(0, shade, 0)


def input(key):
    global direction, next_direction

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
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        step()


init_game()
app.run()
