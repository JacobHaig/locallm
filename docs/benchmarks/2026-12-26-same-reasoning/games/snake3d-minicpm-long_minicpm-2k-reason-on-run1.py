import random
from ursina import *
from ursina import Input

app = Ursina()

# ---------- settings ----------
SIZE = 20
OFFSET = (SIZE - 1) / 2  # 9.5
CELL_SIZE = 0.9

# ---------- scene ----------
ground = Entity(
    model='plane',
    scale=(SIZE + 1, SIZE + 1),
    color=color.color(0, 0, 0, 0.08),
    texture='white_cube',
    z = -1
)
# ground slightly below snake
ground.position = Vec3(0, 0, -0.8)

# camera
camera.position = Vec3(13, 13, 13)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 70

# ---------- snake ----------
snake = []
snake_entities = []
direction = Vec3(1, 0, 0)
score = 0
move_interval = 0.12
game_over = False
move_timer = 0.0

def pos(col, row):
    return Vec3(col - OFFSET, row - OFFSET, 0.5)

def create_segment(p, color=color.white):
    e = Entity(
        model='cube',
        color=color,
        scale=(CELL_SIZE, CELL_SIZE),
        position=p,
        texture='white_cube'
    )
    return e

def init_snake():
    global snake, snake_entities
    snake = [pos(9, 9), pos(8, 9), pos(7, 9)]
    snake_entities.clear()
    for p in snake:
        snake_entities.append(create_segment(p))

# ---------- food ----------
food_entity = None
food_pos = None

def spawn_food():
    global food_pos
    free = []
    for col in range(SIZE):
        for row in range(SIZE):
            p = pos(col, row)
            if p not in snake:
                free.append(p)
    if not free:
        # board full
        game_over = True
        return
    food_pos = random.choice(free)
    food_entity.position = food_pos

def create_food():
    global food_entity
    food_entity = create_segment(food_pos, color=color.red)

# ---------- score & gameover text ----------
score_text = Text(
    text='Score: 0',
    position=(-0.8, 0.45),
    scale=2,
    origin=(-0.5, 0.5),
    color=color.white,
    font='Arial'
)

gameover_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0),
    scale=2,
    origin=(0, 0),
    color=color.red,
    visible=False
)

# ---------- input ----------
def on_input(key):
    global direction
    if key in ('left', 'a'):
        if direction.x != 1:
            direction = Vec3(-1, 0, 0)
    elif key in ('right', 'd'):
        if direction.x != -1:
            direction = Vec3(1, 0, 0)
    elif key in ('up', 'w'):
        if direction.y != -1:
            direction = Vec3(0, 1, 0)
    elif key in ('down', 's'):
        if direction.y != 1:
            direction = Vec3(0, -1, 0)

Input('r', repeat=True, callback=restart)

# ---------- game logic ----------
def move_snake():
    global snake, score, move_interval, game_over, food_pos

    head = snake[-1]
    new_head = head + direction

    # wall collision
    if abs(new_head.x) > OFFSET or abs(new_head.y) > OFFSET:
        game_over = True
        return

    eating = (new_head == food_pos)

    # self collision
    if eating:
        if new_head in snake:
            game_over = True
            return
    else:
        if new_head in snake[:-1]:
            game_over = True
            return

    # apply movement
    snake.append(new_head)
    if eating:
        score += 1
        move_interval = max(0.04, 0.12 - score * 0.0015)
        spawn_food()
        # respawn food entity
        if food_entity:
            food_entity.destroy()
        create_food()
    else:
        # remove tail
        tail = snake.pop()
        tail_entity = snake_entities.pop()
        tail_entity.destroy()

    # add new head
    new_entity = create_segment(new_head, color=color.white)
    snake_entities.append(new_entity)

    # update score text
    score_text.text = f'Score: {score}'

def restart():
    global game_over, score, move_interval, move_timer, direction
    game_over = False
    score = 0
    move_interval = 0.12
    move_timer = 0.0
    direction = Vec3(1, 0, 0)
    init_snake()
    if food_entity:
        food_entity.destroy()
    spawn_food()
    gameover_text.visible = False

# initial setup
init_snake()
spawn_food()

# ---------- update loop ----------
def update():
    global move_timer
    if not game_over:
        move_timer += time.dt
        if move_timer >= move_interval:
            move_timer -= move_interval
            move_snake()
    else:
        # slow down timer? reset
        pass

# handle game over text visibility
def update_texts():
    gameover_text.visible = game_over

# Ursina calls update() each frame; we can also use invoke for text? Not needed.

# But Ursina's update() is defined at module level and called automatically. Yes.

app.run()
