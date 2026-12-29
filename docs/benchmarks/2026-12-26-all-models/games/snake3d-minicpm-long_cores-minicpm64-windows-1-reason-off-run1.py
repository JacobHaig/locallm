import random
import sys
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina()

# ---------- Board setup ----------
GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_WIDTH = GRID_SIZE
BOARD_HEIGHT = GRID_SIZE

# Camera positioned to look down at an angle
camera.position = Vec2(BOARD_WIDTH * 0.7, BOARD_HEIGHT * 0.7)
camera.rotation_y = -45
camera.fov = 90
camera.enable_pipeline = False

# Ground plane (invisible-ish, just for context)
ground = Entity(
    model='plane',
    scale=Vec2(BOARD_WIDTH + 2, BOARD_HEIGHT + 2),
    color=color.rgb(40, 50, 60),
    material=ShadedMaterial(),
    double_sided=True,
)

# Grid lines
for i in range(1, BOARD_WIDTH):
    line = Entity(
        model='quad',
        color=color.rgb(200, 200, 200),
        texture=None,
        position=(i - 0.5, 0, 0),
        scale=(0.05, BOARD_HEIGHT + 2),
        rotation_x=-90,
        parent=ground,
    )
    line2 = Entity(
        model='quad',
        color=color.rgb(200, 200, 200),
        position=(0, i - 0.5, 0),
        scale=(BOARD_WIDTH + 2, 0.05),
        rotation_x=90,
        parent=ground,
    )

# ---------- Snake ----------
snake_color = color.rgb(80, 220, 80)
head_color = color.rgb(40, 180, 40)
body_color = color.rgb(60, 200, 60)

snake = []
snake_speed = 8  # cells per second
base_speed = 8
speed_increase = 0.15
speed_cap = 28

score = 0
high_score = 0
game_over = False
paused = False
direction = Vec2(1, 0)  # right
pending_direction = Vec2(1, 0)

def spawn_snake():
    global snake
    snake = [
        Entity(model='cube', color=body_color, scale=Vec2(0.9, 0.9, 0.9),
               position=Vec2(0, 0, 0), parent=scene),
    ]
    # body segments
    for i in range(1, 4):
        s = Entity(model='cube', color=body_color, scale=Vec2(0.9, 0.9, 0.9),
                   position=Vec2(i * CELL_SIZE, 0, 0), parent=scene)
        snake.append(s)

def spawn_food():
    while True:
        pos = (random.randint(0, BOARD_WIDTH - 1), random.randint(0, BOARD_HEIGHT - 1))
        if not any(abs(pos.x - s.position.x) < 1e-6 and abs(pos.y - s.position.y) < 1e-6 for s in snake):
            food = Entity(
                model='cube',
                color=random.choice([color.red, color.rgb(255, 180, 60), color.magenta]),
                scale=Vec2(0.9, 0.9, 0.9),
                position=Vec2(pos.x * CELL_SIZE, pos.y * CELL_SIZE, 0.5),
                parent=scene,
            )
            return food
    return None

def update():
    global score, high_score, snake_speed, direction, game_over, paused, food, pending_direction

    if game_over or paused:
        return

    # Input
    dx, dy = 0, 0
    if held_keys['w'] or held_keys['up']:
        dy = 1
    if held_keys['s'] or held_keys['down']:
        dy = -1
    if held_keys['a'] or held_keys['left']:
        dx = -1
    if held_keys['d'] or held_keys['right']:
        dx = 1

    if dx != 0 or dy != 0:
        # Prevent 180-degree turns
        if not ((dx == -direction.x and dy == -direction.y) or
                (dx == direction.x and dy == direction.y)):
            direction = Vec2(dx, dy)

    # Apply pending direction (only once per tick to avoid rapid turns)
    if pending_direction is not None:
        direction = pending_direction
        pending_direction = None

    # Speed
    snake_speed = min(speed_cap, base_speed + score * speed_increase)

    # Move snake
    head = snake[0]
    new_head_pos = head.position + direction * CELL_SIZE

    # Wall collision
    if (new_head_pos.x < -0.5 or new_head_pos.x > BOARD_WIDTH - 0.5 or
        new_head_pos.y < -0.5 or new_head_pos.y > BOARD_HEIGHT - 0.5):
        game_over = True
        return

    # Self collision (allow growing tail to move)
    head_cell = (int(round(new_head_pos.x / CELL_SIZE)), int(round(new_head_pos.y / CELL_SIZE)))
    # Check against body excluding tail if we're growing
    check_list = snake[:-1] if food is None or not food.exist else snake
    for segment in snake:
        if abs(segment.position.x - new_head_pos.x) < 1e-6 and abs(segment.position.y - new_head_pos.y) < 1e-6:
            # Allow head to overlap tail only if we're growing and tail will move
            if segment == snake[-1] and food is not None and food.exist:
                pass
            else:
                game_over = True
                return

    # Insert new head
    new_head = Entity(
        model='cube',
        color=head_color,
        scale=Vec2(0.9, 0.9, 0.9),
        position=new_head_pos,
        parent=scene,
    )
    snake.insert(0, new_head)

    # Remove tail if not growing
    if not (food is not None and food.exist and
            abs(new_head_pos.x - food.position.x) < 1e-6 and
            abs(new_head_pos.y - food.position.y) < 1e-6):
        tail = snake.pop()
        destroy(tail)
    else:
        # Eating: keep tail, grow
        score += 1
        if score > high_score:
            high_score = score
        # Spawn new food
        food = spawn_food()
        if food is None:
            # Board full - win
            game_over = True
            return

    # Update food position if it exists but was recreated
    if food is not None and not food.exist:
        food = spawn_food()

    # Update tail colors / positions (optional visual)
    for i, seg in enumerate(snake):
        if i == 0:
            seg.color = head_color
        elif i == 1:
            seg.color = color.rgb(120, 230, 120)
        else:
            seg.color = body_color

    # Score display update
    score_text.text = f"SCORE: {score}"
    high_score_text.text = f"HIGH: {high_score}"

def restart():
    global game_over, paused, score, snake_speed, direction, pending_direction, food
    game_over = False
    paused = False
    score = 0
    snake_speed = base_speed
    direction = Vec2(1, 0)
    pending_direction = Vec2(1, 0)
    score_text.text = f"SCORE: {score}"
    high_score_text.text = f"HIGH: {high_score}"
    for s in snake:
        destroy(s)
    snake.clear()
    spawn_snake()
    if food is not None:
        destroy(food)
    food = None

# Input
def input(key):
    global pending_direction, paused, game_over
    if key == 'r' or key == 'escape':
        if game_over or paused:
            restart()
        else:
            paused = not paused
            if paused:
                pending_direction = None
    if key in ('w', 'up', 'a', 'left', 's', 'down', 'd'):
        # queue direction
        dx, dy = 0, 0
        if key in ('w', 'up'):
            dy = 1
        if key in ('s', 'down'):
            dy = -1
        if key in ('a', 'left'):
            dx = -1
        if key in ('d', 'right'):
            dx = 1
        if dx != 0 or dy != 0:
            if not ((dx == -direction.x and dy == -direction.y) or
                    (dx == direction.x and dy == direction.y)):
                pending_direction = Vec2(dx, dy)

# UI
score_text = Text(text="SCORE: 0", position=(-0.5, 0.45), scale=1.5, color=color.white, origin=('left', 'center'))
high_score_text = Text(text=f"HIGH: {high_score}", position=(0.5, 0.45), scale=1.5, color=color.white, origin=('right', 'center'))
game_over_text = Text(text="GAME OVER\nPress R to Restart", position=(0, 0), scale=2, color=color.red, origin=('center', 'center'), visible=False)

# Initialize
spawn_snake()
food = spawn_food()

# Overlay instructions
instructions = Text(text="WASD / Arrows to move. R to restart.", position=(0, -0.6), scale=1, color=color.white, origin=('center', 'center'))

# Update food existence flag
def tick():
    if food is not None and not food.exist:
        global food
        food = spawn_food()

def update():
    global food
    tick()

# Run
app.run()
