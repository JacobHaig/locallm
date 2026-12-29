from ursina import *

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.08

app = Ursina()
window.title = 'Snake'
window.width = 800
window.height = 800
window.fps = 60

camera.position = (0, -16, 14)
camera.look_at(0, 0, 0)

# Board
Entity(model='plane', position=(0, 0, 0), scale=(GRID, GRID), color=color.dark_gray)

# Border
for i in range(GRID + 1):
    pos = i - GRID / 2
    Entity(model='cube', position=(pos, -GRID / 2, 0.25), scale=(1, 0.2, 0.5), color=color.white)
    Entity(model='cube', position=(pos, GRID / 2, 0.25), scale=(1, 0.2, 0.5), color=color.white)
    Entity(model='cube', position=(-GRID / 2, pos, 0.25), scale=(0.2, 1, 0.5), color=color.white)
    Entity(model='cube', position=(GRID / 2, pos, 0.25), scale=(0.2, 1, 0.5), color=color.white)

score_text = Text(text='Score: 0', position=(0, 0.9), scale=2, color=color.white)
game_over_text = Text(text='Game Over - Press R', position=(0, 0), scale=4, color=color.red, visible=False)

snake = []
snake_entities = []
food = None
food_cell = None
direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
grow_pending = 0

def cell_to_pos(cell):
    c, r = cell
    return (c - GRID / 2 + 0.5, r - GRID / 2 + 0.5, 0.5)

def random_free_cell():
    occupied = set(snake)
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in occupied]
    return free[randint(0, len(free) - 1)]

def spawn_food():
    global food, food_cell
    if food is not None:
        food.destroy()
    food_cell = random_free_cell()
    x, y, z = cell_to_pos(food_cell)
    food = Entity(model='cube', position=(x, y, z), scale=0.6, color=color.red)

def set_direction(new_dir):
    global direction
    if direction[0] == -new_dir[0] and direction[1] == -new_dir[1]:
        return
    direction = new_dir

def reset_game():
    global snake, snake_entities, food, food_cell, direction, score, game_over, move_timer, grow_pending
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    if food is not None:
        food.destroy()
    snake = [(9, 10), (8, 10), (7, 10)]
    direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    grow_pending = 0
    game_over_text.visible = False
    score_text.text = 'Score: 0'
    for i, cell in enumerate(snake):
        x, y, z = cell_to_pos(cell)
        e = Entity(model='cube', position=(x, y, z), scale=0.9, color=color.lime if i == 0 else color.green)
        snake_entities.append(e)
    spawn_food()

def move_snake():
    global snake, score, game_over, grow_pending, move_timer
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        game_over = True
        game_over_text.visible = True
        return

    if new_head in snake:
        game_over = True
        game_over_text.visible = True
        return

    snake.insert(0, new_head)

    if new_head == food_cell:
        score += 1
        grow_pending += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()

    # Rebuild entities
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    for i, cell in enumerate(snake):
        x, y, z = cell_to_pos(cell)
        e = Entity(model='cube', position=(x, y, z), scale=0.9, color=color.lime if i == 0 else color.green)
        snake_entities.append(e)

    if grow_pending > 0:
        grow_pending -= 1
        # Keep tail by not popping; handled by insert/pop logic above.
        # If we ate, we inserted but did not pop, so length grows by 1.
        # grow_pending is not strictly needed; keep for clarity.

def update():
    global move_timer

    if food is not None:
        food.rotation_y += time.dt * 90

    if game_over:
        if input.r:
            reset_game()
        return

    if input.left or input.a:
        set_direction((-1, 0))
    elif input.right or input.d:
        set_direction((1, 0))
    elif input.up or input.w:
        set_direction((0, 1))
    elif input.down or input.s:
        set_direction((0, -1))

    interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.008)
    move_timer += time.dt
    if move_timer >= interval:
        move_timer = 0.0
        move_snake()

reset_game()

app.run()
