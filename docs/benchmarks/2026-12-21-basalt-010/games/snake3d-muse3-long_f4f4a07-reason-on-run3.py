from ursina import *
import random

GRID_SIZE = 20
START_SPEED = 0.25
MIN_SPEED = 0.07
SPEED_INCREASE = 0.01

app = Ursina()
window.title = "3D Snake"
window.width = 1000
window.height = 800
window.fullscreen = False

camera.position = (0, 26, 13)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

snake = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food_entity = None
score = 0
step_interval = START_SPEED
timer = 0.0
game_over = False


def grid_to_world(pos):
    return Vec3(pos[0] - 9.5, 0.55, pos[1] - 9.5)


def create_board():
    Entity(model='cube', position=(0, -0.55, 0), scale=(22, 1, 22), color=color.dark_gray)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            tile_color = color.light_gray if (x + z) % 2 == 0 else color.dark_gray
            Entity(
                model='cube',
                position=(x - 9.5, 0.0, z - 9.5),
                scale=(0.98, 0.1, 0.98),
                color=tile_color,
            )
    Entity(model='cube', position=(0, 0.5, -10.5), scale=(22, 1, 1), color=color.blue)
    Entity(model='cube', position=(0, 0.5, 10.5), scale=(22, 1, 1), color=color.blue)
    Entity(model='cube', position=(-10.5, 0.5, 0), scale=(1, 1, 22), color=color.blue)
    Entity(model='cube', position=(10.5, 0.5, 0), scale=(1, 1, 22), color=color.blue)


create_board()

score_text = Text(
    text="Score: 0",
    parent=camera.ui,
    position=(-0.85, 0.45),
    origin=(-1, 0),
    scale=2,
    color=color.white,
)

instructions_text = Text(
    text="Arrow Keys / WASD to move  -  R to restart",
    parent=camera.ui,
    position=(0, -0.46),
    origin=(0, 0),
    scale=1.5,
    color=color.white,
)

game_over_text = Text(
    text="",
    parent=camera.ui,
    position=(0, 0),
    origin=(0, 0),
    scale=3,
    color=color.red,
    visible=False,
)


def make_segment_entity(pos):
    return Entity(model='cube', position=grid_to_world(pos), scale=0.9, color=color.lime)


def sync_snake():
    for i, pos in enumerate(snake):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(pos)
            snake_entities[i].color = color.yellow if i == 0 else color.lime


def spawn_food():
    global food_pos, food_entity, game_over
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        game_over = True
        game_over_text.text = "You Win!\nPress R to restart"
        game_over_text.visible = True
        return
    food_pos = random.choice(free_cells)
    if food_entity is not None:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(food_pos),
        scale=0.8,
        color=color.red,
    )


def reset_game():
    global snake, snake_entities, direction, next_direction
    global score, step_interval, timer, game_over

    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    step_interval = START_SPEED
    timer = 0.0
    game_over = False

    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    for pos in snake:
        snake_entities.append(make_segment_entity(pos))

    sync_snake()
    score_text.text = f"Score: {score}"
    game_over_text.visible = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f"Game Over!\nScore: {score}\nPress R to restart"
    game_over_text.visible = True
    if snake_entities:
        snake_entities[0].color = color.red


def step_snake():
    global direction, score, step_interval
    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        end_game()
        return

    eating = (new_head == food_pos)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        step_interval = max(MIN_SPEED, step_interval - SPEED_INCREASE)
        score_text.text = f"Score: {score}"
        snake_entities.append(make_segment_entity(new_head))
        spawn_food()
    else:
        snake.pop()

    sync_snake()


def input(key):
    global next_direction, game_over
    if key in ('r', 'R'):
        reset_game()
        return
    if game_over:
        return
    if key in ('up', 'up arrow', 'w', 'W'):
        if next_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down', 'down arrow', 's', 'S'):
        if next_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left', 'left arrow', 'a', 'A'):
        if next_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right', 'right arrow', 'd', 'D'):
        if next_direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global timer
    if food_entity is not None:
        food_entity.rotation_y += 120 * time.dt
    if game_over:
        return
    timer += time.dt
    if timer >= step_interval:
        timer = 0.0
        step_snake()


reset_game()
app.run()
