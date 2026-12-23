from ursina import *
import random

app = Ursina()

window.title = "3D Snake"
window.width = 1024
window.height = 768
window.exit_button.visible = False
window.borderless = False

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_INTERVAL = 0.25
MIN_INTERVAL = 0.08

camera.position = Vec3(0, 32, 24)
camera.fov = 50
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation_x = -55


def world_position(cell):
    return Vec3(
        (cell[0] - (GRID_SIZE - 1) / 2) * CELL_SIZE,
        0.5,
        (cell[1] - (GRID_SIZE - 1) / 2) * CELL_SIZE,
    )


def create_board():
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            col = color.light_gray if (x + z) % 2 == 0 else color.gray
            Entity(
                model="quad",
                rotation_x=-90,
                position=Vec3((x - 9.5) * CELL_SIZE, -0.1, (z - 9.5) * CELL_SIZE),
                scale=(1, 1),
                color=col,
            )
    Entity(model="cube", position=Vec3(0, 0.6, -10.5), scale=Vec3(GRID_SIZE + 2, 1.2, 1), color=color.dark_gray)
    Entity(model="cube", position=Vec3(0, 0.6, 10.5), scale=Vec3(GRID_SIZE + 2, 1.2, 1), color=color.dark_gray)
    Entity(model="cube", position=Vec3(-10.5, 0.6, 0), scale=Vec3(1, 1.2, GRID_SIZE + 2), color=color.dark_gray)
    Entity(model="cube", position=Vec3(10.5, 0.6, 0), scale=Vec3(1, 1.2, GRID_SIZE + 2), color=color.dark_gray)


snake = []
direction = (1, 0)
direction_queue = []
segment_entities = []
food_entity = None
food_pos = None
score = 0
move_interval = INITIAL_INTERVAL
timer = 0.0
game_over = False

score_text = Text(parent=camera.ui, text="Score: 0", position=(-0.85, 0.45), origin_x=0, origin_y=1, scale=2, color=color.white)
game_over_text = Text(parent=camera.ui, text="GAME OVER", position=(0, 0), origin_x=0, origin_y=0, scale=3, color=color.red, visible=False)
Text(parent=camera.ui, text="Arrow Keys / WASD - Move    |    R - Restart", position=(0, -0.45), origin_x=0, origin_y=0, scale=1, color=color.white)


def update_snake_visuals():
    for i, cell in enumerate(snake):
        if i < len(segment_entities):
            segment_entities[i].position = world_position(cell)
            segment_entities[i].color = color.yellow if i == 0 else color.green
        else:
            segment_entities.append(
                Entity(
                    model="cube",
                    position=world_position(cell),
                    scale=Vec3(0.9, 0.9, 0.9),
                    color=color.yellow if i == 0 else color.green,
                )
            )


def spawn_food():
    global food_entity, food_pos
    free_cells = [
        (x, z)
        for x in range(GRID_SIZE)
        for z in range(GRID_SIZE)
        if (x, z) not in snake
    ]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    if food_entity is not None:
        destroy(food_entity)
    food_entity = Entity(
        model="cube",
        position=world_position(food_pos),
        scale=Vec3(0.8, 0.8, 0.8),
        color=color.red,
    )


def set_game_over():
    global game_over
    game_over = True
    if segment_entities:
        segment_entities[0].color = color.red
    game_over_text.text = f"GAME OVER\nScore: {score}\nPress R to Restart"
    game_over_text.visible = True


def step_snake():
    global direction, score, move_interval, game_over
    if game_over:
        return
    if direction_queue:
        nd = direction_queue.pop(0)
        if nd != direction and nd != (-direction[0], -direction[1]):
            direction = nd
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        set_game_over()
        return
    eating = new_head == food_pos
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(MIN_INTERVAL, INITIAL_INTERVAL - score * 0.01)
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()


def reset_game():
    global snake, direction, direction_queue, segment_entities, score, move_interval, timer, game_over, food_entity, food_pos
    for ent in segment_entities:
        destroy(ent)
    segment_entities = []
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    direction_queue = []
    score = 0
    move_interval = INITIAL_INTERVAL
    timer = 0.0
    game_over = False
    score_text.text = "Score: 0"
    game_over_text.visible = False
    update_snake_visuals()
    spawn_food()


def input(key, hold_time=0):
    if key == "r":
        reset_game()
        return
    if game_over:
        return
    direction_map = {
        "up": (0, -1),
        "w": (0, -1),
        "down": (0, 1),
        "s": (0, 1),
        "left": (-1, 0),
        "a": (-1, 0),
        "right": (1, 0),
        "d": (1, 0),
    }
    if key not in direction_map:
        return
    new_dir = direction_map[key]
    last_dir = direction_queue[-1] if direction_queue else direction
    if new_dir == last_dir or new_dir == (-last_dir[0], -last_dir[1]):
        return
    if len(direction_queue) < 3:
        direction_queue.append(new_dir)


def update():
    global timer
    if food_entity is not None:
        food_entity.rotation_y += time.dt * 120
    if game_over:
        return
    timer += time.dt
    while timer >= move_interval and not game_over:
        timer -= move_interval
        step_snake()


create_board()
reset_game()
app.run()
