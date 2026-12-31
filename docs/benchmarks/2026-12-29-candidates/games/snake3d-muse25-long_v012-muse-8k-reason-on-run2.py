from ursina import *
import random

GRID_SIZE = 20

app = Ursina()
window.title = "3D Snake"
window.size = (900, 900)
window.color = color.rgba(20, 20, 30, 1)
window.fps_counter = False

camera.position = Vec3(0, 24, 24)
camera.fov = 50
camera.look_at(Vec3(0, 0, 0))

HEAD_COLOR = color.rgba(140, 255, 140, 1)
BODY_COLOR = color.rgba(45, 190, 45, 1)
FOOD_COLOR = color.rgba(255, 60, 60, 1)

snake = []
snake_entities = []
food = None
food_pos = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
move_interval = 0.25
move_timer = 0.0
game_over = False


def grid_to_world(pos):
    return Vec3(pos[0] - GRID_SIZE / 2 + 0.5, 0.5, pos[1] - GRID_SIZE / 2 + 0.5)


# Board tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = color.rgba(30, 52, 38, 1) if (x + z) % 2 == 0 else color.rgba(38, 62, 46, 1)
        Entity(
            model="cube",
            position=Vec3(x - GRID_SIZE / 2 + 0.5, 0.0, z - GRID_SIZE / 2 + 0.5),
            scale=(1, 0.1, 1),
            color=tile_color,
        )

# Walls
wall_color = color.rgba(130, 130, 145, 1)
Entity(model="cube", position=Vec3(0, 0.5, -10.5), scale=(21, 1, 1), color=wall_color)
Entity(model="cube", position=Vec3(0, 0.5, 10.5), scale=(21, 1, 1), color=wall_color)
Entity(model="cube", position=Vec3(-10.5, 0.5, 0), scale=(1, 1, 21), color=wall_color)
Entity(model="cube", position=Vec3(10.5, 0.5, 0), scale=(1, 1, 21), color=wall_color)

score_text = Text(text="Score: 0", x=-0.85, y=0.45, scale=2, color=color.white)
game_over_text = Text(text="", x=0, y=0, scale=3, color=color.red)
game_over_text.visible = False
Text(text="Arrow Keys / WASD to move - R to restart", x=0, y=-0.45, scale=1.5, color=color.white)


def spawn_food():
    global food, food_pos
    if food:
        food.destroy()
        food = None
    while True:
        pos = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if pos not in snake:
            food_pos = pos
            break
    food = Entity(
        model="cube",
        position=grid_to_world(food_pos),
        scale=0.8,
        color=FOOD_COLOR,
    )


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f"Game Over!\nScore: {score}\nPress R to Restart"
    game_over_text.visible = True
    if snake_entities:
        snake_entities[0].color = color.red


def reset_game():
    global snake, snake_entities, direction, next_direction
    global score, move_interval, move_timer, game_over, food, food_pos

    for ent in snake_entities:
        ent.destroy()
    snake_entities = []

    if food:
        food.destroy()
        food = None
        food_pos = None

    snake = [(10, 10), (9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_interval = 0.25
    move_timer = 0.0
    game_over = False

    for i, pos in enumerate(snake):
        ent = Entity(
            model="cube",
            position=grid_to_world(pos),
            scale=0.9,
            color=HEAD_COLOR if i == 0 else BODY_COLOR,
        )
        snake_entities.append(ent)

    spawn_food()
    score_text.text = f"Score: {score}"
    game_over_text.visible = False


def move_snake():
    global score, move_interval

    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    will_eat = new_head == food_pos
    body_to_check = snake if will_eat else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)

    if will_eat:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.09, 0.25 - score * 0.01)
        head_entity = Entity(
            model="cube",
            position=grid_to_world(new_head),
            scale=0.9,
            color=HEAD_COLOR,
        )
        snake_entities.insert(0, head_entity)
        for i, ent in enumerate(snake_entities):
            ent.color = HEAD_COLOR if i == 0 else BODY_COLOR
        spawn_food()
    else:
        tail_entity = snake_entities.pop()
        snake_entities.insert(0, tail_entity)
        tail_entity.position = grid_to_world(new_head)
        for i, ent in enumerate(snake_entities):
            ent.color = HEAD_COLOR if i == 0 else BODY_COLOR


def input(key):
    global next_direction

    if key == "r":
        reset_game()
        return

    if game_over:
        return

    candidate = None
    if key == "up" or key == "w":
        candidate = (0, -1)
    elif key == "down" or key == "s":
        candidate = (0, 1)
    elif key == "left" or key == "a":
        candidate = (-1, 0)
    elif key == "right" or key == "d":
        candidate = (1, 0)

    if candidate is None:
        return
    if candidate == (-direction[0], -direction[1]):
        return
    if candidate != direction:
        next_direction = candidate


def update():
    global move_timer, direction

    if food:
        food.rotation_y += time.dt * 90

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer -= move_interval
        direction = next_direction
        move_snake()


reset_game()
app.run()
