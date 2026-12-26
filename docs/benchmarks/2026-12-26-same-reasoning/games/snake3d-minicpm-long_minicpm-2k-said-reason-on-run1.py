import random
from ursina import *

app = Ursina()

# ---------- constants ----------
SIZE = 20
CELL = 0.9
BOARD_Y = 0.45

# ---------- board ----------
def build_board():
    for x in range(-SIZE // 2, SIZE // 2):
        for z in range(-SIZE // 2, SIZE // 2):
            c = Entity(
                model='cube',
                origin=(-0.5, -0.5),
                scale=(CELL, CELL, CELL),
                position=Vec3(x, BOARD_Y, z),
                color=Color(0.18, 0.38, 0.22),
                shader=Shader(lines=Shader.VertexColor),
            )

# ---------- score text ----------
score_text = None

def init_score_text():
    global score_text
    score_text = Text(
        text='Score: 0',
        position=(-0.82, 0.45),
        scale=1.2,
        origin=(0, 0),
        color=Color(1, 1, 1),
        bg=False,
    )

# ---------- game state ----------
snake = []
direction = Vec3(1, 0, 0)
score = 0
speed = 0.12
step_time = speed
game_over = False
food_pos = None
food_entity = None
snake_entities = []

# ---------- restart ----------
def restart():
    global snake, direction, score, speed, step_time, game_over, food_pos, food_entity, snake_entities
    snake = [Vec3(0, BOARD_Y, 0), Vec3(1, BOARD_Y, 0), Vec3(-1, BOARD_Y, 0), Vec3(-2, BOARD_Y, 0)]
    direction = Vec3(1, 0, 0)
    score = 0
    speed = 0.12
    step_time = speed
    game_over = False
    spawn_food()
    snake_entities.clear()
    for p in snake:
        e = Entity(model='cube', origin=(-0.5, -0.5), scale=(CELL + 0.05, CELL + 0.05, CELL + 0.05),
                   position=p, color=Color(0.3, 0.8, 0.3), emissive=Color(0.2, 0.6, 0.2))
        snake_entities.append(e)
    update_score_text()

def spawn_food():
    global food_pos, food_entity
    while True:
        x = random.randint(-SIZE // 2 + 1, SIZE // 2 - 1)
        z = random.randint(-SIZE // 2 + 1, SIZE // 2 - 1)
        pos = Vec3(x, BOARD_Y, z)
        if not any(p == pos for p in snake):
            food_pos = pos
            break
    food_entity = Entity(
        model='cube',
        origin=(-0.5, -0.5),
        scale=(CELL + 0.05, CELL + 0.05, CELL + 0.05),
        position=food_pos,
        color=Color(1, 0.3, 0.3),
        emissive=Color(1, 0.3, 0.3),
        material=Material(emissive=Color(1, 0.3, 0.3)),
    )

def update_score_text():
    if score_text:
        score_text.text = f'Score: {score}'

# ---------- input ----------
def input(key):
    global game_over
    if key == 'r' or key == 'space':
        restart()
        return
    if game_over:
        return
    new_dir = None
    if key in ('arrow_up', 'w'):
        new_dir = Vec3(0, 0, 1)
    elif key in ('arrow_down', 's'):
        new_dir = Vec3(0, 0, -1)
    elif key in ('arrow_left', 'a'):
        new_dir = Vec3(-1, 0, 0)
    elif key in ('arrow_right', 'd'):
        new_dir = Vec3(1, 0, 0)
    if new_dir is not None:
        # don't allow reversing into yourself
        if new_dir.x != -direction.x or new_dir.z != -direction.z:
            direction = new_dir

# ---------- update ----------
def update():
    global snake, snake_entities, score, speed, step_time, game_over, food_pos, food_entity
    if game_over:
        return
    # move
    head = snake[0]
    new_head = head + direction
    # wall collision
    if abs(new_head.x) > SIZE // 2 or abs(new_head.z) > SIZE // 2:
        game_over = True
        return
    # self collision (allow moving into tail cell only if not eating? simple: any body cell)
    if any(p == new_head for p in snake):
        game_over = True
        return
    eating = (food_pos is not None) and (new_head == food_pos)
    snake.insert(0, new_head)
    e = Entity(
        model='cube',
        origin=(-0.5, -0.5),
        scale=(CELL + 0.05, CELL + 0.05, CELL + 0.05),
        position=new_head,
        color=Color(0.3, 0.8, 0.3),
        emissive=Color(0.2, 0.6, 0.2),
    )
    snake_entities.insert(0, e)
    if eating:
        score += 10
        speed = max(0.05, min(0.035, speed - 0.0025))
        step_time = speed
        spawn_food()
    else:
        tail = snake.pop()
        snake_entities.pop()
        # optional fade? skip
    update_score_text()

# ---------- scene ----------
build_board()
init_score_text()

# camera: 3D angle top-down
camera.position = Vec3(17, 11, 14)
camera.look_at(Vec3(0, 0.9, 0))
camera.rotation_y = -38
camera.fov = 90

# lights
DirectionalLight()

# ground-ish floor slightly below
for x in range(-SIZE//2 - 1, SIZE//2 + 2):
    for z in range(-1, 2):
        pass  # not needed

# banner for game over
banner = None

def show_banner():
    global banner
    banner = Entity(
        model='cube',
        origin=(-0.5, -0.5),
        scale=(6, 1.2, 2),
        position=Vec3(0, 1.2, 0),
        color=Color(1, 0, 0),
        material=Material(emissive=Color(1, 0, 0)),
        ignore_scale=True,
    )
    t1 = Text(text='GAME OVER', position=(0, 1.7), scale=2, origin=(0,0), color=Color(1,1,1))
    t2 = Text(text='Press R to restart', position=(0, 1.1), scale=1.4, origin=(0,0), color=Color(1,1,1))
    # just use two texts

def hide_banner():
    global banner
    if banner:
        banner.disable()
        banner = None

def game_over_handler():
    global game_over, banner
    if not game_over:
        return
    if banner is None:
        banner = Entity(
            model='cube',
            origin=(-0.5, -0.5),
            scale=(6, 1.2, 2),
            position=Vec3(0, 1.2, 0),
            color=Color(1, 0, 0),
            material=Material(emissive=Color(1, 0, 0)),
        )
    t1 = Text(text='GAME OVER', position=(0, 1.7), scale=2, origin=(0,0), color=Color(1,1,1))
    t2 = Text(text='Press R to restart', position=(0, 1.1), scale=1.4, origin=(0,0), color=Color(1,1,1))

def update():
    global game_over, snake, snake_entities, score, speed, step_time, food_pos, food_entity
    if game_over:
        show_banner()
        return
    # timed step
    global step_time
    if time.time() - getattr(update, 'last_step', 0) >= step_time:
        update.last_step = time.time()
        # move logic (same as above, but careful not to duplicate)
        head = snake[0]
        new_head = head + direction
        if abs(new_head.x) > SIZE // 2 or abs(new_head.z) > SIZE // 2:
            game_over = True
            return
        if any(p == new_head for p in snake):
            game_over = True
            return
        eating = (food_pos is not None) and (new_head == food_pos)
        snake.insert(0, new_head)
        e = Entity(
            model='cube', origin=(-0.5,-0.5),
            scale=(CELL+0.05, CELL+0.05, CELL+0.05),
            position=new_head,
            color=Color(0.3,0.8,0.3),
            material=Material(emissive=Color(0.2,0.6,0.2)),
        )
        snake_entities.insert(0, e)
        if eating:
            score += 10
            speed = max(0.05, min(0.035, speed - 0.0025))
            step_time = speed
            spawn_food()
        else:
            snake.pop()
            snake_entities.pop()
        update_score_text()

# Hmm, defining update twice is bad. Let me write a single update() that uses a step counter.
