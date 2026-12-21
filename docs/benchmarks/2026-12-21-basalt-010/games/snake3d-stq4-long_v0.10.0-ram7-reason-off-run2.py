from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.2
SPEED_MIN = 0.07
SPEED_DECREASE = 0.003

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Entity.model = 'cube'

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(40, 80, 40), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

wall_color = color.rgb(100, 100, 100)
wall_height = 0.5
for i in range(-1, GRID_SIZE + 1):
    Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.2), position=(i * CELL_SIZE - CELL_SIZE / 2 + CELL_SIZE / 2, 0, -CELL_SIZE / 2), color=wall_color)
    Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.2), position=(i * CELL_SIZE - CELL_SIZE / 2 + CELL_SIZE / 2, 0, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2), color=wall_color)
    Entity(model='cube', scale=(0.2, wall_height, CELL_SIZE), position=(-CELL_SIZE / 2, 0, i * CELL_SIZE - CELL_SIZE / 2 + CELL_SIZE / 2), color=wall_color)
    Entity(model='cube', scale=(0.2, wall_height, CELL_SIZE), position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2, 0, i * CELL_SIZE - CELL_SIZE / 2 + CELL_SIZE / 2), color=wall_color)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE), position=(i * CELL_SIZE - CELL_SIZE / 2, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2), color=color.rgb(60, 100, 60), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02), position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, i * CELL_SIZE - CELL_SIZE / 2), color=color.rgb(60, 100, 60), parent=grid_lines)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.white, origin=(0, 0), anchor='center')

snake_body = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
snake_positions = []


def grid_to_world(gx, gz):
    x = gx * CELL_SIZE - CELL_SIZE / 2 + CELL_SIZE / 2 - CELL_SIZE / 2
    z = gz * CELL_SIZE - CELL_SIZE / 2 + CELL_SIZE / 2 - CELL_SIZE / 2
    return (x, 0.5, z)


def grid_to_world_pos(gx, gz):
    x = (gx + 0.5) * CELL_SIZE - CELL_SIZE / 2
    z = (gz + 0.5) * CELL_SIZE - CELL_SIZE / 2
    return (x, 0.5, z)


def spawn_food():
    global food_entity
    free_cells = []
    occupied = set(snake_positions)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=grid_to_world_pos(pos[0], pos[1]),
                             color=color.rgb(255, 50, 50))


def init_game():
    global snake_body, snake_entities, direction, next_direction, score, game_over, move_timer, current_speed, snake_positions, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_body = []
    snake_entities = []
    snake_positions = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        snake_positions.append((gx, start_z))
        e = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=grid_to_world_pos(gx, start_z),
                   color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 150, 50))
        snake_entities.append(e)

    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ['up arrow', 'w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ['down arrow', 's']:
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ['left arrow', 'a']:
        if direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ['right arrow', 'd']:
        if direction != (1, 0):
            next_direction = (1, 0)


def update(input_time):
    global direction, next_direction, score, game_over, move_timer, current_speed, snake_positions

    if game_over:
        return

    move_timer += input_time
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    if new_head in snake_body:
        game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    snake_body.insert(0, new_head)
    snake_positions.insert(0, new_head)

    food_pos = (int((food_entity.x + CELL_SIZE / 2) / CELL_SIZE), int((food_entity.z + CELL_SIZE / 2) / CELL_SIZE))

    if new_head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_DECREASE)
        spawn_food()
        new_e = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=grid_to_world_pos(*snake_body[-1]),
                       color=color.rgb(0, 150, 50))
        snake_entities.append(new_e)
    else:
        snake_body.pop()
        snake_positions.pop()
        old = snake_entities.pop()
        destroy(old)

    for i, e in enumerate(snake_entities):
        e.position = grid_to_world_pos(snake_body[i][0], snake_body[i][1])
        if i == 0:
            e.color = color.rgb(0, 220, 0)
        else:
            e.color = color.rgb(0, 100 + (i * 5) % 100, 50)


init_game()
app.run()
