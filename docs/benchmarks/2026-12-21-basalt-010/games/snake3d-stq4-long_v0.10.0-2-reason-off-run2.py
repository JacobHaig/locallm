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
HEAD_COLOR = color.rgb(0, 255, 50)

base_speed = 0.2
min_speed = 0.07
speed_increment = 0.005

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_pos = (10, 10)
score = 0
game_over = False
move_timer = 0
current_speed = base_speed

snake_models = []
food_model = None
wall_objects = []
score_text = None
game_over_text = None
restart_text = None

window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (10, 22, 28)
camera.rotation = (45, 0, 0)


def create_walls():
    for x in range(GRID_SIZE):
        wall_objects.append(Entity(model='cube', color=WALL_COLOR, scale=(CELL_SIZE, 0.5, 0.2),
                                   position=(x * CELL_SIZE + CELL_SIZE / 2, 0.25, -0.5)))
        wall_objects.append(Entity(model='cube', color=WALL_COLOR, scale=(CELL_SIZE, 0.5, 0.2),
                                   position=(x * CELL_SIZE + CELL_SIZE / 2, 0.25, GRID_SIZE * CELL_SIZE + 0.5)))
    for y in range(GRID_SIZE):
        wall_objects.append(Entity(model='cube', color=WALL_COLOR, scale=(0.2, 0.5, CELL_SIZE),
                                   position=(-0.5, 0.25, y * CELL_SIZE + CELL_SIZE / 2)))
        wall_objects.append(Entity(model='cube', color=WALL_COLOR, scale=(0.2, 0.5, CELL_SIZE),
                                   position=(GRID_SIZE * CELL_SIZE + 0.5, 0.25, y * CELL_SIZE + CELL_SIZE / 2)))


def create_floor():
    floor = Entity(model='cube', color=color.rgb(40, 40, 40), scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
                   position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.05, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2))
    for x in range(GRID_SIZE + 1):
        Entity(model='cube', color=color.rgb(60, 60, 60), scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
               position=(x * CELL_SIZE - CELL_SIZE / 2, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2))
    for y in range(GRID_SIZE + 1):
        Entity(model='cube', color=color.rgb(60, 60, 60), scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
               position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, y * CELL_SIZE - CELL_SIZE / 2))


def grid_to_world(gx, gy):
    return (gx * CELL_SIZE, 0.5, gy * CELL_SIZE)


def spawn_food():
    global food_pos, food_model
    free_cells = []
    occupied = set((s[0], s[1]) for s in snake_segments)
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free_cells.append((x, y))
    if free_cells:
        food_pos = random.choice(free_cells)
        if food_model:
            destroy(food_model)
        food_model = Entity(model='cube', color=FOOD_COLOR, scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                            position=grid_to_world(food_pos[0], food_pos[1]))


def create_snake():
    global snake_segments, snake_models
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_segments = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
    snake_models = []
    for i, seg in enumerate(snake_segments):
        c = HEAD_COLOR if i == 0 else BODY_COLOR
        model = Entity(model='cube', color=c, scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=grid_to_world(seg[0], seg[1]))
        snake_models.append(model)


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45), scale=2, color=color.white)


def show_game_over():
    global game_over_text, restart_text
    game_over_text = Text(text='GAME OVER', position=(0, 0.1), origin=(0, 0), scale=4, color=color.red)
    restart_text = Text(text='Press R to restart', position=(0, -0.1), origin=(0, 0), scale=2, color=color.white)


def restart_game():
    global snake_direction, next_direction, score, game_over, current_speed, move_timer
    global food_pos, food_model, game_over_text, restart_text

    for model in snake_models:
        destroy(model)
    if food_model:
        destroy(food_model)
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)

    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = base_speed
    move_timer = 0

    create_snake()
    spawn_food()
    update_score_text()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if next_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if next_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if next_direction != (-1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if next_direction != (1, 0):
            next_direction = (1, 0)


def move_snake():
    global snake_segments, snake_direction, next_direction, food_pos, score, game_over, current_speed

    snake_direction = next_direction
    head = snake_segments[0]
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        show_game_over()
        return

    # Check self collision
    if new_head in snake_segments:
        game_over = True
        show_game_over()
        return

    # Add new head
    snake_segments.insert(0, new_head)

    # Check food
    if new_head == food_pos:
        score += 1
        update_score_text()
        current_speed = max(min_speed, base_speed - score * speed_increment)
        spawn_food()
    else:
        snake_segments.pop()

    # Update models
    for i, model in enumerate(snake_models):
        model.position = grid_to_world(snake_segments[i][0], snake_segments[i][1])

    # Add model for new segment if grew
    while len(snake_models) < len(snake_segments):
        model = Entity(model='cube', color=BODY_COLOR, scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=grid_to_world(snake_segments[len(snake_models)][0], snake_segments[len(snake_models)][1]))
        snake_models.append(model)

    # Update head color
    if snake_models:
        snake_models[0].color = HEAD_COLOR
    if len(snake_models) > 1:
        snake_models[1].color = BODY_COLOR


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()


create_floor()
create_walls()
create_snake()
spawn_food()
update_score_text()

app.run()
