from ursina import *
import random

# ---------- Initialization ----------
app = Ursina()
window.color = color.rgb(30, 30, 50)
window.title = "3D Snake"

CELL = 1.0
GRID = 20
HALF = GRID // 2  # 10
BOUND = HALF - 0.5  # 9.5

# Colors
BG = color.rgb(35, 35, 55)
GRID_C = color.rgb(70, 70, 90)
HEAD_C = color.rgb(120, 255, 130)
BODY_C = color.rgb(60, 210, 60)
FOOD_C = color.rgb(255, 90, 90)
TEXT_C = color.rgb(240, 240, 240)

# ---------- Camera ----------
camera.position = Vec3(22, 22, 16)
camera.look_at(Vec3(0, 0, 0))
camera.rotation_y = -35
camera.fov = 70

# ---------- Board grid ----------
grid_entity = Entity(
    model='grid',
    color=GRID_C,
    thickness=0.08,
    scale=(GRID, GRID),
    position=(0, 0, -0.01),
    ignore_scale=True
)

# ---------- Score text ----------
score_text = Text(
    text='Score: 0',
    position=(-0.7, 0.45),
    scale=1.8,
    color=TEXT_C,
    origin=('left', 'bottom'),
    letter_spacing=2
)

gameover_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0),
    scale=2.2,
    color=color.red,
    origin=('center', 'center'),
    text_line_spacing=1.2
)
gameover_text.enabled = False

# ---------- Game state ----------
snake_positions = [(9, 9), (8, 9), (7, 9)]  # head first, grid coords 0..19
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food_entity = None
score = 0
game_over = False
update_interval = 0.2
level = 0

# ---------- Snake initialization ----------
def init_snake():
    global snake_entities
    snake_entities = []
    for i, (gx, gy) in enumerate(snake_positions):
        c = HEAD_C if i == 0 else BODY_C
        e = Entity(
            model='cube',
            color=c,
            scale=(0.75, 0.75, 0.75),
            position=(gx - BOUND, gy - BOUND, 0),
            z=-0.1
        )
        snake_entities.append(e)

init_snake()

# ---------- Food ----------
def spawn_food():
    global food_pos, food_entity
    while True:
        gx = random.randint(0, GRID - 1)
        gy = random.randint(0, GRID - 1)
        if (gx, gy) not in snake_positions:
            food_pos = (gx, gy)
            break
    if food_entity:
        food_entity.destroy()
    food_entity = Entity(
        model='cube',
        color=FOOD_C,
        scale=(0.7, 0.7, 0.7),
        position=(food_pos[0] - BOUND, food_pos[1] - BOUND, 0.6),
        z=0.1
    )

spawn_food()

# ---------- Input ----------
def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r' or key == 'r_click':
            restart()
        return
    if key in ('w', 'up'):
        if next_direction != (0, -1) and direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('s', 'down'):
        if next_direction != (0, 1) and direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('a', 'left'):
        if next_direction != (-1, 0) and direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('d', 'right'):
        if next_direction != (1, 0) and direction != (-1, 0):
            next_direction = (1, 0)

# ---------- Restart ----------
def restart():
    global snake_positions, snake_entities, score, game_over, direction, next_direction, update_interval
    game_over = False
    score = 0
    update_interval = 0.2
    direction = (1, 0)
    next_direction = (1, 0)
    snake_positions = [(9, 9), (8, 9), (7, 9)]
    if score_text:
        score_text.text = 'Score: 0'
    if gameover_text:
        gameover_text.enabled = False
    # Clear entities
    for e in snake_entities:
        e.destroy()
    for e in list([food_entity]):
        if e:
            e.destroy()
    food_entity = None
    snake_entities = []
    init_snake()
    spawn_food()

# ---------- Update ----------
def update():
    global snake_positions, snake_entities, food_pos, food_entity, score, game_over, direction, next_direction, update_interval
    if game_over:
        return
    direction = next_direction
    head = snake_positions[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])
    
    eating = (new_head == food_pos)
    
    # Wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over = True
        gameover_text.enabled = True
        return
    
    # Self collision
    if eating:
        if new_head in snake_positions:
            game_over = True
            gameover_text.enabled = True
            return
    else:
        if new_head in snake_positions[:-1]:
            game_over = True
            gameover_text.enabled = True
            return
    
    # Insert new head position
    snake_positions.insert(0, new_head)
    
    # Update entities positions
    for i, e in enumerate(snake_entities):
        gx, gy = snake_positions[i]
        e.position = (gx - BOUND, gy - BOUND, 0)
    
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        update_interval = max(0.04, 1.0 / (5 + score))
        # Add new head entity
        gx, gy = new_head
        e = Entity(
            model='cube',
            color=HEAD_C,
            scale=(0.75, 0.75, 0.75),
            position=(gx - BOUND, gy - BOUND, 0),
            z=-0.1
        )
        snake_entities.insert(0, e)
        spawn_food()
    else:
        # Remove tail
        tail_pos = snake_positions.pop()
        tail_entity = snake_entities.pop()
        tail_entity.destroy()
    
    # Move camera slightly following snake? Optional.
    # Just keep camera fixed.

# ---------- Update interval setter ----------
def set_update_interval():
    global update_interval
    update_interval = max(0.04, 1.0 / (5 + score))

set_update_interval()

# ---------- Run ----------
def update_timer():
    global update_interval
    # This is called every frame; we use time-based movement
    pass

# Use a time-based approach with fixed interval
last_move_time = 0
def update():
    global last_move_time, update_interval
    if game_over:
        return
    now = time.time()
    if now - last_move_time >= update_interval:
        last_move_time = now
        # ... actual movement logic here (same as above but without redundant code)
        
# Let's define the real update with timing:
def real_update():
    global last_move_time, update_interval
    if game_over:
        return
    now = time.time()
    if now - last_move_time >= update_interval:
        last_move_time = now
        direction = next_direction
        head = snake_positions[0]
        new_head = (head[0] + direction[0], head[1] + direction[1])
        
        eating = (new_head == food_pos)
        
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            game_over = True
            gameover_text.enabled = True
            return
        
        if eating:
            if new_head in snake_positions:
                game_over = True
                gameover_text.enabled = True
                return
        else:
            if new_head in snake_positions[:-1]:
                game_over = True
                gameover_text.enabled = True
                return
        
        snake_positions.insert(0, new_head)
        
        for i, e in enumerate(snake_entities):
            gx, gy = snake_positions[i]
            e.position = (gx - BOUND, gy - BOUND, 0)
        
        if eating:
            score += 1
            score_text.text = f'Score: {score}'
            update_interval = max(0.04, 1.0 / (5 + score))
            gx, gy = new_head
            e = Entity(
                model='cube',
                color=HEAD_C,
                scale=(0.75, 0.75, 0.75),
                position=(gx - BOUND, gy - BOUND, 0),
                z=-0.1
            )
            snake_entities.insert(0, e)
            spawn_food()
        else:
            tail_pos = snake_positions.pop()
            tail_entity = snake_entities.pop()
            tail_entity.destroy()

# Replace the update function
app.update = real_update

# Start the app
app.run()
