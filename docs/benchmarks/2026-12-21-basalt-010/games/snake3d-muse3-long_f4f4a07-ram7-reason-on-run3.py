from ursina import *
import random
import math

GRID_SIZE = 20
CELL_SIZE = 1
START_INTERVAL = 0.25
MIN_INTERVAL = 0.07

app = Ursina()
window.title = "3D Snake"
window.size = (900, 700)

camera.position = Vector3(0, 24, 14)
camera.look_at(Vector3(0, 0, 0))
camera.fov = 50

snake = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = (0, 0)
food_entity = None
score = 0
move_interval = START_INTERVAL
move_timer = 0.0
pulse_time = 0.0
game_over = False


def grid_to_world(gx, gy):
    return Vector3(gx - GRID_SIZE / 2 + 0.5, 0.5, gy - GRID_SIZE / 2 + 0.5)


def create_board():
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            tile_color = color.rgb(70, 70, 70) if (x + y) % 2 == 0 else color.rgb(45, 45, 45)
            Entity(
                model="cube",
                position=Vector3(x - GRID_SIZE / 2 + 0.5, -0.1, y - GRID_SIZE / 2 + 0.5),
                scale=(CELL_SIZE, 0.2, CELL_SIZE),
                color=tile_color,
            )
    wall_color = color.rgb(180, 40, 40)
    Entity(model="cube", position=Vector3(0, 0.5, -GRID_SIZE / 2 - 0.5), scale=(GRID_SIZE + 1, 1, 1), color=wall_color)
    Entity(model="cube", position=Vector3(0, 0.5, GRID_SIZE / 2 + 0.5), scale=(GRID_SIZE + 1, 1, 1), color=wall_color)
    Entity(model="cube", position=Vector3(-GRID_SIZE / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID_SIZE + 1), color=wall_color)
    Entity(model="cube", position=Vector3(GRID_SIZE / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID_SIZE + 1), color=wall_color)


def spawn_food():
    global food_pos, food_entity
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free_cells:
        food_pos = None
        if food_entity:
            destroy(food_entity)
            food_entity = None
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model="cube", position=grid_to_world(*food_pos), scale=0.8, color=color.red)


def update_snake_visuals():
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model="cube", scale=0.9, color=color.green))
    for i, entity in enumerate(snake_entities):
        entity.position = grid_to_world(*snake[i])
        entity.color = color.lime if i == 0 else color.green


def set_game_over():
    global game_over
    game_over = True
    game_over_text.enabled = True
    if snake_entities:
        snake_entities[0].color = color.red


def step_snake():
    global direction, score, move_interval
    if game_over:
        return
    direction = next_direction
    head_x, head_y = snake[0]
    new_head = (head_x + direction[0], head_y + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return
    eating = new_head == food_pos
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return
    snake.insert(0, new_head)
    if eating:
        score += 10
        score_text.text = f"Score: {score}"
        move_interval = max(MIN_INTERVAL, move_interval - 0.01)
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()


def reset_game():
    global snake, direction, next_direction, score, move_interval, move_timer, pulse_time, game_over, food_entity
    for entity in snake_entities:
        destroy(entity)
    snake_entities.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_interval = START_INTERVAL
    move_timer = 0.0
    pulse_time = 0.0
    game_over = False
    score_text.text = "Score: 0"
    game_over_text.enabled = False
    update_snake_visuals()
    spawn_food()


def input(key):
    global next_direction
    if key == "r":
        reset_game()
        return
    if game_over:
        return
    if key in ("up", "w"):
        new_dir = (0, -1)
    elif key in ("down", "s"):
        new_dir = (0, 1)
    elif key in ("left", "a"):
        new_dir = (-1, 0)
    elif key in ("right", "d"):
        new_dir = (1, 0)
    else:
        return
    if new_dir != (-direction[0], -direction[1]):
        next_direction = new_dir


def update():
    global move_timer, pulse_time
    pulse_time += time.dt
    if food_entity:
        pulse = 0.8 + 0.12 * math.sin(pulse_time * 6)
        food_entity.scale = (pulse, pulse, pulse)
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step_snake()


create_board()
score_text = Text(text="Score: 0", position=(-0.85, 0.45), origin_x=-1, origin_y=1, scale=2, color=color.white)
game_over_text = Text(text="GAME OVER\nPress R to Restart", position=(0, 0), origin_x=0, origin_y=0, scale=3, color=color.red, enabled=False)
Text(text="Arrow Keys / WASD to move", position=(0, -0.45), origin_x=0, origin_y=-1, scale=1, color=color.white)

reset_game()
app.run()
