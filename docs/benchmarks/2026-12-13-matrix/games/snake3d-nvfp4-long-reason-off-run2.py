from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
scene.background.color = color.rgb(30, 30, 50)

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

DirectionalLight('main light', direction=Vec3(-1, -2, 1), shadows=True)
AmbientLight(color=color.rgb(80, 80, 100))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(40, 80, 40),
    shader=lit_with_shadows_shader
)

grid_lines = EntityGroup()
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=color.rgb(60, 110, 60))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=color.rgb(60, 110, 60))

wall_color = color.rgb(100, 60, 60)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = EntityGroup()
Entity(parent=walls, model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color)
Entity(parent=walls, model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color)
Entity(parent=walls, model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color)
Entity(parent=walls, model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf', enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray,
                  font='VeraMono.ttf')

snake_segments = []
snake_entities = []
food_entity = None
snake_direction = RIGHT
next_direction = RIGHT
score = 0
game_over = False
paused = False
move_timer = 0.0
current_speed = INITIAL_SPEED
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def world_to_grid(pos):
    gx = int(pos.x / CELL_SIZE + GRID_SIZE / 2)
    gz = int(pos.z / CELL_SIZE + GRID_SIZE / 2)
    return gx, gz


def is_valid(gx, gz):
    return 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE


def spawn_food():
    global food_entity
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(0.7, 0.7, 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def add_segment(gx, gz, is_head=False):
    pos = grid_to_world(gx, gz)
    if is_head:
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=pos,
                   color=color.rgb(0, 200, 0), shader=lit_with_shadows_shader)
    else:
        e = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=pos,
                   color=color.rgb(0, 160, 50), shader=lit_with_shadows_shader)
    snake_entities.append(e)
    snake_segments.append((gx, gz))
    occupied.add((gx, gz))


def init_game():
    global snake_segments, snake_entities, food_entity, snake_direction, next_direction
    global score, game_over, move_timer, current_speed, occupied, game_over_text

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_entities = []
    occupied = set()
    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED
    game_over_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        add_segment(start_x - i, start_z, is_head=(i == 0))

    spawn_food()
    update_score()


def update_score():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {current_speed:.1f}'


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def set_direction(new_dir):
    global next_direction
    if (new_dir + snake_direction).length() < 0.01:
        return
    next_direction = new_dir


def input(key):
    global snake_direction, next_direction

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        set_direction(UP)
    elif key in ('down arrow', 's'):
        set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        set_direction(RIGHT)
    elif key == 'p':
        global paused
        paused = not paused


def move_snake():
    global snake_direction, next_direction, score, current_speed, food_entity

    snake_direction = next_direction
    head = snake_segments[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    if not is_valid(new_head[0], new_head[1]):
        end_game()
        return

    if new_head in occupied:
        end_game()
        return

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        ate = True
        score += 1
        current_speed = min(MAX_SPEED, INITIAL_SPEED + score * SPEED_INCREMENT)
        update_score()

    add_segment(new_head[0], new_head[1], is_head=True)

    if len(snake_entities) > 1:
        old_head = snake_entities[1]
        old_head.color = color.rgb(0, 160, 50)
        old_head.scale = (0.8, 0.8, 0.8)

    if len(snake_entities) > 2:
        old_old = snake_entities[2]
        old_old.color = color.rgb(0, 130, 40)

    if not ate:
        tail = snake_segments[-1]
        occupied.discard(tail)
        snake_segments.pop()
        destroy(snake_entities[-1])
        snake_entities.pop()

    if ate:
        spawn_food()


def update(dt):
    global move_timer

    if game_over or paused:
        return

    if food_entity:
        food_entity.rotation.y += 90 * dt
        food_entity.y = 0.5 + 0.1 * sin(time.real_time * 3)

    move_timer += dt
    interval = 1.0 / current_speed

    while move_timer >= interval:
        move_timer -= interval
        move_snake()
        if game_over:
            break


init_game()
app.run()
