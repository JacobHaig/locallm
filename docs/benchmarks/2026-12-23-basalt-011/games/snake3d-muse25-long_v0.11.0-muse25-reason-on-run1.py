from ursina import *
import random

GRID_SIZE = 20
INITIAL_INTERVAL = 0.25
MIN_INTERVAL = 0.08

app = Ursina()

camera.position = Vec3(0, 27, 19)
camera.fov = 60
camera.look_at(Vec3(0, 0, 0))

snake = []
direction = (1, 0)
direction_changed = False
food_pos = None
food_entity = None
snake_entities = []
score = 0
move_interval = INITIAL_INTERVAL
move_timer = 0.0
is_game_over = False

score_text = Text(text="Score: 0", parent=camera.ui, position=(-0.9, 0.45), origin=(-1, 1), scale=2, color=color.white)
instructions_text = Text(text="WASD / Arrow Keys to move - R to restart", parent=camera.ui, position=(-0.9, -0.45), origin=(-1, -1), scale=1.5, color=color.white)
game_over_text = Text(text="", parent=camera.ui, position=(0, 0), origin=(0, 0), scale=3, color=color.white)
game_over_text.visible = False
game_over_text.enabled = False

Entity(model="cube", scale=(21, 1, 21), position=(0, -0.6, 0), color=rgb(25, 25, 30))

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = rgb(46, 94, 46) if (x + z) % 2 == 0 else rgb(58, 114, 58)
        Entity(model="cube", scale=(0.95, 0.2, 0.95), position=(x - GRID_SIZE / 2 + 0.5, 0, z - GRID_SIZE / 2 + 0.5), color=tile_color)

wall_color = rgb(130, 130, 140)
Entity(model="cube", scale=(21, 2, 1), position=(0, 1, -10.5), color=wall_color)
Entity(model="cube", scale=(21, 2, 1), position=(0, 1, 10.5), color=wall_color)
Entity(model="cube", scale=(1, 2, 21), position=(-10.5, 1, 0), color=wall_color)
Entity(model="cube", scale=(1, 2, 21), position=(10.5, 1, 0), color=wall_color)


def grid_to_world(pos):
    return Vec3(pos[0] - GRID_SIZE / 2 + 0.5, 0.6, pos[1] - GRID_SIZE / 2 + 0.5)


def spawn_food():
    global food_pos
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in snake]
    if not free_cells:
        set_game_over()
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        food_entity.position = grid_to_world(food_pos)


def update_snake_visuals():
    for i, pos in enumerate(snake):
        if i < len(snake_entities):
            ent = snake_entities[i]
            ent.position = grid_to_world(pos)
            if i == 0:
                ent.color = rgb(255, 200, 0)
                ent.scale = (1.05, 0.9, 1.05)
            else:
                ent.color = rgb(50, 180, 70)
                ent.scale = (0.9, 0.9, 0.9)


def reset_game():
    global snake, direction, direction_changed, food_entity, score, move_interval, move_timer, is_game_over
    for ent in snake_entities:
        destroy(ent)
    snake_entities.clear()
    snake = [(5, 10), (4, 10), (3, 10), (2, 10)]
    direction = (1, 0)
    direction_changed = False
    score = 0
    move_interval = INITIAL_INTERVAL
    move_timer = 0.0
    is_game_over = False
    score_text.text = "Score: 0"
    game_over_text.visible = False
    game_over_text.enabled = False
    for pos in snake:
        ent = Entity(model="cube", scale=(0.9, 0.9, 0.9), color=rgb(50, 180, 70), position=grid_to_world(pos))
        snake_entities.append(ent)
    if food_entity is None:
        food_entity = Entity(model="cube", scale=0.8, color=rgb(255, 50, 50), position=grid_to_world((0, 0)))
    spawn_food()
    update_snake_visuals()


def set_game_over():
    global is_game_over
    if is_game_over:
        return
    is_game_over = True
    game_over_text.text = f"Game Over!\nScore: {score}\nPress R to restart"
    game_over_text.visible = True
    game_over_text.enabled = True


def step():
    global direction_changed, score, move_interval
    direction_changed = False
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
        score_text.text = f"Score: {score}"
        move_interval = max(MIN_INTERVAL, INITIAL_INTERVAL - score * 0.012)
        new_ent = Entity(model="cube", scale=(0.9, 0.9, 0.9), color=rgb(50, 180, 70), position=grid_to_world(snake[-1]))
        snake_entities.append(new_ent)
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()


def input(key):
    global direction, direction_changed
    if key in ("r", "R"):
        reset_game()
        return
    if is_game_over:
        return
    new_dir = None
    if key in ("up", "up arrow", "w", "W"):
        new_dir = (0, -1)
    elif key in ("down", "down arrow", "s", "S"):
        new_dir = (0, 1)
    elif key in ("left", "left arrow", "a", "A"):
        new_dir = (-1, 0)
    elif key in ("right", "right arrow", "d", "D"):
        new_dir = (1, 0)
    if new_dir is None:
        return
    if direction_changed:
        return
    if new_dir == direction or new_dir == (-direction[0], -direction[1]):
        return
    direction = new_dir
    direction_changed = True


def update():
    global move_timer
    if is_game_over:
        return
    if food_entity:
        food_entity.rotation_y += time.dt * 120
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        step()


reset_game()
app.run()
