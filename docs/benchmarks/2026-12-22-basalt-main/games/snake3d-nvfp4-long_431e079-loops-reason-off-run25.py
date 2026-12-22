from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2
    Entity(model='cube', position=(pos, 0, 0), scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
           color=color.color(180, 0, 0.3), parent=grid_lines)
    Entity(model='cube', position=(0, 0, pos), scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
           color=color.color(180, 0, 0.3), parent=grid_lines)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.05, 0), color=color.color(120, 40, 0.85),
               shader=lit_with_shadows_shader)

walls = []
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
walls.append(Entity(model='cube', position=(0, wall_h / 2, half), scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_h, 0.3), color=color.gray(0.3)))
walls.append(Entity(model='cube', position=(0, wall_h / 2, -half), scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_h, 0.3), color=color.gray(0.3)))
walls.append(Entity(model='cube', position=(half, wall_h / 2, 0), scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.5), color=color.gray(0.3)))
walls.append(Entity(model='cube', position=(-half, wall_h / 2, 0), scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.5), color=color.gray(0.3)))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gz):
    x = gx * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    z = gz * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    return (x, 0.3, z)


def create_snake():
    global snake_segments, snake_direction, next_direction
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
                     position=grid_to_world(start_x, start_z - i),
                     color=color.green, shader=lit_with_shadows_shader)
        snake_segments.append(seg)
    snake_direction = (0, 1)
    next_direction = (0, 1)


def spawn_food():
    global food_entity, food_pos
    if food_entity:
        destroy(food_entity)
    occupied = set((int((s.x + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE),
                    int((s.z + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE))
                   for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=grid_to_world(food_pos[0], food_pos[1]),
                         color=color.red, shader=lit_with_shadows_shader)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nScore: {}\nPress R to restart'.format(score)
    game_over_text.enabled = True


def restart():
    global score, game_over, current_speed, move_interval
    for s in snake_segments:
        destroy(s)
    if food_entity:
        destroy(food_entity)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
        return
    if key in ('up arrow', 'w'):
        if next_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if next_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if next_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if next_direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, score, current_speed, move_interval, snake_direction, next_direction, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < move_interval:
        return
    move_timer = 0

    snake_direction = next_direction

    head = snake_segments[-1]
    head_gx = int((head.x + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE)
    head_gz = int((head.z + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE)

    new_gx = head_gx + snake_direction[0]
    new_gz = head_gz + snake_direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        seg_gx = int((seg.x + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE)
        seg_gz = int((seg.z + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE)
        if seg_gx == new_gx and seg_gz == new_gz:
            end_game()
            return

    snake_segments.insert(0, Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
                                    position=grid_to_world(new_gx, new_gz),
                                    color=color.green, shader=lit_with_shadows_shader))

    if food_entity and new_gx == food_pos[0] and new_gz == food_pos[1]:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        destroy(food_entity)
        food_entity = None
        spawn_food()
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        move_interval = current_speed
    else:
        destroy(snake_segments.pop())

    for i, seg in enumerate(snake_segments):
        ratio = i / max(len(snake_segments) - 1, 1)
        seg.color = color.lerp(color.green, color.dark_green, ratio)


create_snake()
spawn_food()
app.run()
