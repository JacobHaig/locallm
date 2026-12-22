from ursina import *
import random

app = Ursina()
window.title = "3D Snake"

GRID_SIZE = 20
START_INTERVAL = 0.35
MIN_INTERVAL = 0.08

camera.position = (0, 28, 18)
camera.look_at(Vec3(0, 0, 0))

sun = DirectionalLight()
sun.look_at(Vec3(1, -1, 0))

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        Entity(
            model='cube',
            scale=(0.98, 0.2, 0.98),
            position=(x - 9.5, -0.1, z - 9.5),
            color=color.dark_gray if (x + z) % 2 == 0 else color.gray,
        )

Entity(model='cube', scale=(22, 1, 1), position=(0, 0.5, -10.5), color=color.red)
Entity(model='cube', scale=(22, 1, 1), position=(0, 0.5, 10.5), color=color.red)
Entity(model='cube', scale=(1, 1, 22), position=(-10.5, 0.5, 0), color=color.red)
Entity(model='cube', scale=(1, 1, 22), position=(10.5, 0.5, 0), color=color.red)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-1, 1), scale=2, color=color.white, parent=camera.ui)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5, color=color.red, parent=camera.ui)
game_over_text.visible = False

snake = []
snake_entities = []
food_pos = (0, 0)
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
move_interval = START_INTERVAL
move_timer = 0.0
game_over = False


def grid_to_world(gx, gz):
    return Vec3(gx - 9.5, 0.4, gz - 9.5)


def sync_snake():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', scale=0.8, color=color.green))
    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos[0], pos[1])
        snake_entities[i].color = color.yellow if i == 0 else color.green


def spawn_food():
    global food_pos, food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in snake]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_entity is not None:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.7, position=grid_to_world(food_pos[0], food_pos[1]), color=color.red)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f"GAME OVER!\nScore: {score}\nPress R to restart"
    game_over_text.visible = True


def reset_game():
    global snake, direction, next_direction, score, move_interval, move_timer, game_over, snake_entities, food_entity
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_interval = START_INTERVAL
    move_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    sync_snake()
    spawn_food()


def try_set_direction(new_dir):
    global next_direction
    if new_dir == next_direction:
        return
    if new_dir == (-next_direction[0], -next_direction[1]):
        return
    next_direction = new_dir


def step():
    global direction, score, move_interval
    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return
    eating = new_head == food_pos
    if eating:
        if new_head in snake:
            end_game()
            return
    else:
        if new_head in snake[:-1]:
            end_game()
            return
    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.015)
        spawn_food()
    else:
        snake.pop()
    sync_snake()


def update():
    global move_timer
    if food_entity is not None:
        food_entity.rotation_y += time.dt * 120
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()


def input(key):
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('left', 'a'):
        try_set_direction((-1, 0))
    elif key in ('right', 'd'):
        try_set_direction((1, 0))
    elif key in ('up', 'w'):
        try_set_direction((0, -1))
    elif key in ('down', 's'):
        try_set_direction((0, 1))


reset_game()
app.run()
