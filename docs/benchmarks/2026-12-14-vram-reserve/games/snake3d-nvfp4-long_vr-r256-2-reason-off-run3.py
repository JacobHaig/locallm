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

camera.position = (0, 22, -14)
camera.rotation = (55, 0, 0)
camera.fov = 60

sky.color = color.rgb(30, 30, 50)
DirectionalLight(y=30, shadows=True)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='quad', scale=(GRID_SIZE * CELL_SIZE, 0.02, 1),
           position=(pos, 0.01, 0), rotation=(90, 0, 0),
           color=color.rgb(60, 60, 80), unlit=True)
    Entity(model='quad', scale=(GRID_SIZE * CELL_SIZE, 0.02, 1),
           position=(0, 0.01, pos), rotation=(90, 0, 90),
           color=color.rgb(60, 60, 80), unlit=True)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, 0, 0), color=color.rgb(40, 50, 40),
               shader=lit_with_shadows_shader)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    {'pos': (0, wall_height / 2, half + wall_thickness / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)},
    {'pos': (0, wall_height / 2, -half - wall_thickness / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)},
    {'pos': (half + wall_thickness / 2, wall_height / 2, 0), 'scale': (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)},
    {'pos': (-half - wall_thickness / 2, wall_height / 2, 0), 'scale': (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)},
]

for w in walls:
    Entity(model='cube', position=w['pos'], scale=w['scale'],
           color=color.rgb(100, 100, 120), shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0), anchor_v='center')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), anchor_v='center')

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
speed = INITIAL_SPEED
move_timer = 0.0
game_over = False
snake_head_entity = None
snake_body_entities = []


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                         position=grid_to_world(food_position[0], food_position[1]) + Vec3(0, 0, 0),
                         color=color.rgb(255, 50, 50), shader=lit_with_shadows_shader)


def create_snake():
    global snake_head_entity
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_segments = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]

    snake_head_entity = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                               position=grid_to_world(*snake_segments[0]),
                               color=color.rgb(50, 200, 50), shader=lit_with_shadows_shader)

    snake_body_entities = []
    for i in range(1, len(snake_segments)):
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                   position=grid_to_world(*snake_segments[i]),
                   color=color.rgb(30, 160, 30), shader=lit_with_shadows_shader)
        snake_body_entities.append(e)


def add_segment():
    head = snake_segments[0]
    neck = snake_segments[1]
    dx = head[0] - neck[0]
    dy = head[1] - neck[1]
    new_seg = (head[0] + dx, head[1] + dy)
    snake_segments.append(new_seg)
    e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
               position=grid_to_world(*new_seg),
               color=color.rgb(30, 160, 30), shader=lit_with_shadows_shader)
    snake_body_entities.append(e)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def restart_game():
    global snake_segments, snake_direction, next_direction, score, speed
    global move_timer, game_over, snake_head_entity, snake_body_entities
    global food_entity, food_position

    if snake_head_entity:
        destroy(snake_head_entity)
    for e in snake_body_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body_entities = []
    snake_head_entity = None
    food_entity = None
    food_position = None

    snake_direction = RIGHT
    next_direction = RIGHT
    score = 0
    speed = INITIAL_SPEED
    move_timer = 0.0
    game_over = False

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'

    create_snake()
    spawn_food()


def input(key):
    global next_direction, snake_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if snake_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if snake_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if snake_direction != LEFT:
            next_direction = RIGHT


def update(input):
    global move_timer, snake_direction, next_direction, score, speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if new_head in snake_segments:
        end_game()
        return

    # Move snake: insert new head
    snake_segments.insert(0, new_head)

    # Check food
    ate = False
    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(speed + SPEED_INCREMENT, MAX_SPEED)
        add_segment()
        spawn_food()
        ate = True

    if not ate:
        snake_segments.pop()

    # Update visuals
    snake_head_entity.position = grid_to_world(*snake_segments[0])

    for i, e in enumerate(snake_body_entities):
        if i < len(snake_segments) - 1:
            e.position = grid_to_world(*snake_segments[i + 1])

    # Remove extra entities if needed (shouldn't happen normally)
    while len(snake_body_entities) > len(snake_segments) - 1:
        destroy(snake_body_entities.pop())


create_snake()
spawn_food()

app.run()
