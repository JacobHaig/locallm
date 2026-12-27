from ursina import *
import random

GRID = 20
CELL = 1.0
START_INTERVAL = 0.35
MIN_INTERVAL = 0.12

app = Ursina(title="3D Snake")

# Camera looking down at an angle
camera.position = Vec3(0, 28, -18)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# Board
board = Entity(
    model="quad",
    position=Vec3(0, -0.5, 0),
    scale=(GRID * CELL, GRID * CELL, 1),
    color=color.dark_gray,
    texture="checkerboard",
    texture_scale=(GRID, GRID),
)

# Border walls (visual)
wall_color = color.orange
for i in range(GRID + 1):
    Entity(model="cube", position=Vec3(i - GRID / 2 - 0.5, 0, -GRID / 2 - 0.5), scale=(1, 1, 1), color=wall_color)
    Entity(model="cube", position=Vec3(i - GRID / 2 - 0.5, 0, GRID / 2 + 0.5), scale=(1, 1, 1), color=wall_color)
    Entity(model="cube", position=Vec3(-GRID / 2 - 0.5, 0, i - GRID / 2 - 0.5), scale=(1, 1, 1), color=wall_color)
    Entity(model="cube", position=Vec3(GRID / 2 + 0.5, 0, i - GRID / 2 - 0.5), scale=(1, 1, 1), color=wall_color)

snake_entities = []
food_entity = None

snake = []
direction = Vec2(1, 0)
pending_direction = Vec2(1, 0)
food = None
score = 0
game_over = False
step_timer = 0.0
interval = START_INTERVAL

score_text = Text("Score: 0", position=(-0.48, 0.48), scale=0.05, color=color.white)
title_text = Text("3D SNAKE", position=(0, 0.48), scale=0.06, color=color.white, alignment="center")
game_over_text = Text("GAME OVER\nPress R to restart", position=(0, 0), scale=0.08, color=color.red, alignment="center", enabled=False)
hint_text = Text("Arrows / WASD to move", position=(0.48, -0.48), scale=0.04, color=color.white, alignment="right")

def cell_to_world(cell):
    return Vec3(cell.x - (GRID - 1) / 2, 0.5, cell.y - (GRID - 1) / 2)

def spawn_food():
    global food
    free = []
    for x in range(GRID):
        for y in range(GRID):
            if Vec2(x, y) not in snake:
                free.append(Vec2(x, y))
    if not free:
        return
    food = random.choice(free)
    global food_entity
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model="cube",
        position=cell_to_world(food),
        scale=(0.8, 0.8, 0.8),
        color=color.red,
        rotation_y=45,
    )

def rebuild_snake():
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    for i, cell in enumerate(snake):
        e = Entity(
            model="cube",
            position=cell_to_world(cell),
            scale=(0.9, 0.9, 0.9),
            color=color.lime if i == 0 else color.green,
        )
        snake_entities.append(e)

def reset_game():
    global snake, direction, pending_direction, score, game_over, step_timer, interval
    snake = [Vec2(9, 10), Vec2(8, 10), Vec2(7, 10)]
    direction = Vec2(1, 0)
    pending_direction = Vec2(1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    interval = START_INTERVAL
    score_text.text = "Score: 0"
    game_over_text.enabled = False
    rebuild_snake()
    spawn_food()

def step():
    global direction, score, game_over, interval
    if game_over:
        return
    direction = pending_direction
    new_head = snake[0] + direction
    # Wall collision
    if new_head.x < 0 or new_head.x >= GRID or new_head.y < 0 or new_head.y >= GRID:
        game_over = True
        game_over_text.enabled = True
        return
    # Self collision (allow tail cell if it will move, unless eating)
    body_to_check = snake[:-1] if new_head != food else snake
    if new_head in body_to_check:
        game_over = True
        game_over_text.enabled = True
        return
    snake.insert(0, new_head)
    if new_head == food:
        score += 1
        score_text.text = f"Score: {score}"
        interval = max(MIN_INTERVAL, interval * 0.95)
        spawn_food()
    else:
        snake.pop()
    rebuild_snake()

def input(key):
    global pending_direction, game_over
    if key == "r":
        reset_game()
        return
    if game_over:
        return
    if key in ("up arrow", "w"):
        if direction.y != -1:
            pending_direction = Vec2(0, -1)
    elif key in ("down arrow", "s"):
        if direction.y != 1:
            pending_direction = Vec2(0, 1)
    elif key in ("left arrow", "a"):
        if direction.x != 1:
            pending_direction = Vec2(-1, 0)
    elif key in ("right arrow", "d"):
        if direction.x != -1:
            pending_direction = Vec2(1, 0)

def update():
    global step_timer
    if game_over:
        return
    step_timer += time.dt
    if step_timer >= interval:
        step_timer = 0.0
        step()

reset_game()
app.run()
