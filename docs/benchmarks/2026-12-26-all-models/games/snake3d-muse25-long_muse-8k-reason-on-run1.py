from ursina import *
import random

GRID_SIZE = 20
CELL_SIZE = 1

app = Ursina(title="3D Snake")

# Board
def create_board():
    Entity(position=(0, -0.1, 0), scale=(GRID_SIZE, 0.2, GRID_SIZE), color=color.black)
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            tile_color = color.dark_gray if (x + z) % 2 == 0 else color.gray
            Entity(
                position=((x - GRID_SIZE / 2 + 0.5) * CELL_SIZE, 0, (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE),
                scale=(CELL_SIZE, 0.1, CELL_SIZE),
                color=tile_color,
            )
    # Walls
    Entity(position=(0, 0.5, -GRID_SIZE / 2 - 0.5), scale=(GRID_SIZE + 2, 1, 1), color=color.dark_blue)
    Entity(position=(0, 0.5, GRID_SIZE / 2 + 0.5), scale=(GRID_SIZE + 2, 1, 1), color=color.dark_blue)
    Entity(position=(-GRID_SIZE / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID_SIZE + 2), color=color.dark_blue)
    Entity(position=(GRID_SIZE / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID_SIZE + 2), color=color.dark_blue)

create_board()

# Camera looking down at an angle
camera.position = (0, 22, -16)
camera.look_at(Vec3(0, 0, 0))

# UI
score_text = Text("Score: 0", x=-0.9, y=0.45, scale=2, origin="top_left")
controls_text = Text("Arrow Keys / WASD to move - R to restart", x=-0.9, y=-0.9, scale=1.5, origin="top_left")
game_over_text = Text("", x=0, y=0, scale=3, origin="center", visible=False)

# Game state
snake = []
segments = []
food = None
food_pos = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
move_interval = 0.16
timer = 0
playing = True

def grid_to_world(pos):
    return Vec3(
        (pos[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
        0.5,
        (pos[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
    )

def create_segment(pos, is_head=False):
    return Entity(
        model="cube",
        color=color.lime if is_head else color.green,
        scale=0.95 if is_head else 0.85,
        position=grid_to_world(pos),
    )

def spawn_food():
    global food, food_pos
    if food:
        destroy(food)
        food = None
    while True:
        candidate = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if candidate not in snake:
            food_pos = candidate
            break
    food = Entity(model="cube", color=color.red, scale=0.7, position=grid_to_world(food_pos))

def update_snake_entities():
    while len(segments) < len(snake):
        segments.append(create_segment(snake[len(segments)], is_head=False))
    while len(segments) > len(snake):
        destroy(segments.pop())
    for i, pos in enumerate(snake):
        segments[i].position = grid_to_world(pos)
        segments[i].color = color.lime if i == 0 else color.green
        segments[i].scale = 0.95 if i == 0 else 0.85

def game_over():
    global playing
    playing = False
    game_over_text.text = f"Game Over!\nScore: {score}\nPress R to restart"
    game_over_text.visible = True

def step():
    global direction, score, move_interval
    direction = next_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over()
        return

    will_eat = new_head == food_pos
    body = snake if will_eat else snake[:-1]
    if new_head in body:
        game_over()
        return

    snake.insert(0, new_head)
    if will_eat:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.05, move_interval - 0.007)
        spawn_food()
    else:
        snake.pop()
    update_snake_entities()

def reset_game():
    global snake, segments, food, food_pos, direction, next_direction, score, move_interval, timer, playing
    for seg in segments:
        destroy(seg)
    segments.clear()
    if food:
        destroy(food)
        food = None
        food_pos = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    move_interval = 0.16
    timer = 0
    playing = True
    for i, pos in enumerate(snake):
        segments.append(create_segment(pos, is_head=(i == 0)))
    spawn_food()
    score_text.text = f"Score: {score}"
    game_over_text.visible = False

def input(key):
    global next_direction
    if key == "r":
        reset_game()
        return
    if not playing:
        return
    new_dir = None
    if key in ("up", "w"):
        new_dir = (0, 1)
    elif key in ("down", "s"):
        new_dir = (0, -1)
    elif key in ("left", "a"):
        new_dir = (-1, 0)
    elif key in ("right", "d"):
        new_dir = (1, 0)
    if new_dir is None:
        return
    if new_dir == (-next_direction[0], -next_direction[1]):
        return
    if new_dir == next_direction:
        return
    next_direction = new_dir

def update():
    global timer
    if food:
        food.rotation_y += 120 * time.dt
    if not playing:
        return
    timer += time.dt
    if timer >= move_interval:
        timer -= move_interval
        step()

reset_game()
app.run()
