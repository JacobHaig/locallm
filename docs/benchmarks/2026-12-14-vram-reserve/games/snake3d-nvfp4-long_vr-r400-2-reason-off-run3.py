from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8b4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity, food_position
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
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
    food_entity.y = 0.35


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, current_speed, move_timer, food_entity, food_position
    global game_over_text

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    game_over_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(start_x, start_z - i),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        seg.x = start_x
        seg.z = start_z - i
        snake_segments.append(seg)

    snake_segments[0].color = color.from_hex('#00ff55')
    spawn_food()
    update_score()


def update_score():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {len(snake_segments)}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def move_snake():
    global snake_direction, next_direction, score, current_speed

    snake_direction = next_direction
    head = snake_segments[0]
    new_x = head.x + snake_direction[0]
    new_z = head.z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.x == new_x and seg.z == new_z:
            end_game()
            return

    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
        position=grid_to_world(new_x, new_z),
        color=color.from_hex('#00cc44'),
        shader=lit_with_shadows_shader
    )
    new_seg.x = new_x
    new_seg.z = new_z

    snake_segments.insert(0, new_seg)

    if new_x == food_position[0] and new_z == food_position[1]:
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        update_score()
        spawn_food()
    else:
        old = snake_segments.pop()
        destroy(old)

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.from_hex('#00ff55')
        else:
            t = i / max(len(snake_segments) - 1, 1)
            r = int(0 * (1 - t))
            g = int(204 - 100 * t)
            b = int(68 - 40 * t)
            seg.color = color.rgb(r, g, b)


def input(key):
    global next_direction, game_over, paused

    if game_over:
        if key == 'r':
            init_game()
        return

    if key == 'p':
        paused = not paused
        return

    if paused:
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


def update(input):
    global move_timer

    if game_over or paused:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
