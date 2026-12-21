from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BODY_COLOR = color.rgb(0, 180, 0)
HEAD_COLOR = color.rgb(50, 255, 50)

camera.position = (0, 22, 18)
camera.rotation = (55, 0, 0)

board = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE), position=(0, -0.01, 0),
               color=color.rgb(34, 120, 34), texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE / 2 + i
    Entity(model='plane', scale=(GRID_SIZE, 0.01, 0.02), position=(0, 0.01, pos), color=color.rgb(50, 150, 50))
    Entity(model='plane', scale=(0.02, 0.01, GRID_SIZE), position=(pos, 0.01, 0), color=color.rgb(50, 150, 50))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR)
Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin='center', enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_body_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
base_speed = 0.2
current_speed = base_speed
move_timer = 0


def grid_to_world(gx, gz):
    wx = gx - GRID_SIZE / 2 + 0.5
    wz = gz - GRID_SIZE / 2 + 0.5
    return (wx, 0.5, wz)


def spawn_food():
    global food_entity
    occupied = set((seg[0], seg[1]) for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    pos = random.choice(free_cells)
    wx, wy, wz = grid_to_world(pos[0], pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', position=(wx, wy, wz), scale=0.7, color=FOOD_COLOR)
    food_entity.rotation_y = 45


def init_game():
    global snake_segments, snake_body_entities, direction, next_direction, score
    global game_over, current_speed, move_timer, food_entity

    for ent in snake_body_entities:
        destroy(ent)
    snake_body_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = base_speed
    move_timer = 0

    for i, seg in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(seg[0], seg[1])
        if i == 0:
            ent = Entity(model='cube', position=(wx, wy, wz), scale=0.9, color=HEAD_COLOR)
        else:
            ent = Entity(model='cube', position=(wx, wy, wz), scale=0.85, color=BODY_COLOR)
        snake_body_entities.append(ent)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_snake():
    global direction, next_direction, score, current_speed, game_over

    if not game_over:
        direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    wx, wy, wz = grid_to_world(new_head[0], new_head[1])
    head_ent = Entity(model='cube', position=(wx, wy, wz), scale=0.9, color=HEAD_COLOR)
    snake_body_entities.insert(0, head_ent)

    if snake_body_entities[1]:
        snake_body_entities[1].color = HEAD_COLOR

    food_pos = None
    if food_entity:
        food_pos = (int(food_entity.x + GRID_SIZE / 2), int(food_entity.z + GRID_SIZE / 2))

    if new_head == food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        current_speed = max(0.07, base_speed - score * 0.003)
        speed_text.text = f'Speed: {current_speed:.2f}s'
        spawn_food()
    else:
        tail = snake_segments.pop()
        if snake_body_entities:
            destroy(snake_body_entities.pop())

    for i, seg in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(seg[0], seg[1])
        if snake_body_entities[i]:
            snake_body_entities[i].position = (wx, wy, wz)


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


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        update_snake()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


init_game()
app.run()
