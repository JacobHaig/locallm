from ursina import *
import random

GRID_SIZE = 20

window.title = "3D Snake"
window.size = (900, 700)

camera.position = (0, 30, -24)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# 20x20 checkerboard floor
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        col = color.rgb(215, 215, 215) if (x + z) % 2 == 0 else color.rgb(175, 175, 175)
        Entity(model='cube', color=col, scale=(1, 0.2, 1), position=(x - 9.5, 0, z - 9.5))

# Walls
wall_color = color.rgb(75, 75, 85)
Entity(model='cube', color=wall_color, scale=(22, 1.2, 1), position=(0, 0.6, -10.5))
Entity(model='cube', color=wall_color, scale=(22, 1.2, 1), position=(0, 0.6, 10.5))
Entity(model='cube', color=wall_color, scale=(1, 1.2, 22), position=(-10.5, 0.6, 0))
Entity(model='cube', color=wall_color, scale=(1, 1.2, 22), position=(10.5, 0.6, 0))

# UI
score_text = Text(text="Score: 0", parent=camera.ui, position=(-0.88, 0.45), origin_x=-1, origin_y=1, color=color.white)
score_text.scale = 2

game_over_text = Text(text="GAME OVER!\nPress R to restart", parent=camera.ui, position=(0, 0.05), origin_x=0, origin_y=0, color=color.red)
game_over_text.scale = 3
game_over_text.visible = False

hint_text = Text(text="Arrow keys / WASD to move  |  R to restart", parent=camera.ui, position=(0, -0.45), origin_x=0, origin_y=-1, color=color.white)

HEAD_COLOR = color.rgb(0, 220, 0)
BODY_COLOR = color.rgb(0, 160, 0)

snake = []
snake_entities = []
food = None
food_pos = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
speed_interval = 0.35
timer = 0.0
game_over = False


def world_position(gx, gz):
    return Vec3(gx - 9.5, 0.55, gz - 9.5)


def make_segment(pos):
    return Entity(model='cube', color=BODY_COLOR, scale=0.9, position=world_position(*pos))


def spawn_food():
    global food, food_pos, game_over
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in snake]
    if not free_cells:
        food = None
        food_pos = None
        game_over = True
        game_over_text.visible = True
        return
    food_pos = random.choice(free_cells)
    food = Entity(model='cube', color=color.red, scale=0.8, position=world_position(*food_pos))


def reset_game():
    global snake, snake_entities, food, direction, next_direction, score, speed_interval, timer, game_over
    for seg in snake_entities:
        destroy(seg)
    snake_entities = []
    if food:
        destroy(food)
        food = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    speed_interval = 0.35
    timer = 0.0
    game_over = False
    snake_entities = [make_segment(pos) for pos in snake]
    snake_entities[0].color = HEAD_COLOR
    score_text.text = f"Score: {score}"
    game_over_text.visible = False
    spawn_food()


def set_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True
    if snake_entities:
        snake_entities[0].color = color.red


def step():
    global direction, score, speed_interval
    if game_over:
        return
    direction = next_direction
    head_x, head_z = snake[0]
    new_head = (head_x + direction[0], head_z + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return

    eating = (new_head == food_pos)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        speed_interval = max(0.12, speed_interval - 0.01)
        score_text.text = f"Score: {score}"
        snake_entities.insert(0, make_segment(new_head))
        spawn_food()
    else:
        tail_entity = snake_entities.pop()
        snake_entities.insert(0, tail_entity)

    for i, pos in enumerate(snake):
        snake_entities[i].position = world_position(*pos)
        snake_entities[i].color = HEAD_COLOR if i == 0 else BODY_COLOR


def input(key):
    global next_direction
    if key in ('r', 'R'):
        reset_game()
        return
    if game_over:
        return

    new_dir = None
    if key in ('up', 'w'):
        new_dir = (0, 1)
    elif key in ('down', 's'):
        new_dir = (0, -1)
    elif key in ('left', 'a'):
        new_dir = (-1, 0)
    elif key in ('right', 'd'):
        new_dir = (1, 0)

    if new_dir is None:
        return
    if new_dir == next_direction:
        return
    if new_dir == (-next_direction[0], -next_direction[1]):
        return
    next_direction = new_dir


def update(dt=None):
    global timer
    if food:
        food.rotation_y += 120 * time.dt
    if game_over:
        return
    timer += time.dt
    if timer >= speed_interval:
        timer = 0.0
        step()


reset_game()
app.run()
