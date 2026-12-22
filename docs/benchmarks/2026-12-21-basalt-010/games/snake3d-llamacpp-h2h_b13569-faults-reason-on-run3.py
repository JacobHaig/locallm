from ursina import *
import random

GRID = 20          # 20x20 board
CELL = 1.0         # world size of one cell
BASE_SPEED = 0.22  # seconds per step at start
MIN_SPEED = 0.07   # fastest step interval

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# ---------------- Camera ----------------
camera.position = (0, 22, 16)
camera.rotation_x = 58
camera.fov = 55

# ---------------- Board ----------------
board_size = GRID * CELL
floor = Entity(model='plane', scale=(board_size, 1, board_size),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(60, 110, 60),
               collider=BoxCollider(size=(board_size, 0.1, board_size), origin=y=-0.05))

# checker overlay
for gx in range(GRID):
    for gy in range(GRID):
        if (gx + gy) % 2 == 0:
            Entity(model='plane', scale=(CELL, 1, CELL),
                   position=(gx - GRID / 2 + 0.5, 0.001, gy - GRID / 2 + 0.5),
                   color=color.rgb(50, 100, 50))

# walls
wall_h = 1.0
wall_color = color.rgb(150, 150, 170)
half = board_size / 2
walls = [
    ((0, wall_h / 2, -half - 0.5), (board_size + 2, wall_h, 1)),
    ((0, wall_h / 2,  half + 0.5), (board_size + 2, wall_h, 1)),
    ((-half - 0.5, wall_h / 2, 0), (1, wall_h, board_size)),
    (( half + 0.5, wall_h / 2, 0), (1, wall_h, board_size)),
]
for pos, scale in walls:
    Entity(model='cube', position=pos, scale=scale, color=wall_color, collider=BoxCollider())

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(0, 0.92, 0),
                  origin=(0, 0), scale=1.6, color=color.white)
over_text = Text(text='', position=(0, 0.5, 0), origin=(0, 0),
                 scale=2.2, color=color.red)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(0, 0.04, 0), origin=(0, 0), scale=1.0,
                 color=color.rgba(255, 255, 255, 180))

# ---------------- Helpers ----------------
def world_pos(cell):
    x, y = cell
    return Vec3((x - GRID / 2 + 0.5) * CELL, 0.5 * CELL, (y - GRID / 2 + 0.5) * CELL)

def make_snake_segment(cell, head=False):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                  position=world_pos(cell),
                  color=color.lime if head else color.rgb(0, 180, 60),
                  collider=BoxCollider(size=(0.9, 0.9, 0.9)))

def make_food(cell):
    return Entity(model='cube', scale=(0.8, 0.8, 0.8),
                  position=world_pos(cell) + Vec3(0, 0.15, 0),
                  color=color.red, rotation_y=45)

# ---------------- Game state ----------------
snake = []
segments = []
food = None
food_entity = None
direction = Vec3(1, 0, 0)
pending_direction = direction
move_timer = 0.0
move_interval = BASE_SPEED
score = 0
game_over = False

def spawn_food():
    global food, food_entity
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game()  # board full: you win!
        return
    food = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = make_food(food)

def reset_game():
    global snake, segments, direction, pending_direction, move_timer
    global move_interval, score, game_over, food, food_entity
    for e in segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    segments = []
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = Vec3(1, 0, 0)
    pending_direction = direction
    move_timer = 0.0
    move_interval = BASE_SPEED
    score = 0
    game_over = False
    score_text.text = f'Score: {score}'
    over_text.text = ''
    for i, cell in enumerate(snake):
        segments.append(make_snake_segment(cell, head=(i == 0)))
    spawn_food()

def end_game():
    global game_over
    game_over = True
    over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'

def input(key):
    if key == 'r':
        reset_game()

def get_input_direction():
    if held_keys['up arrow'] or held_keys['w']:
        return Vec3(0, 0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        return Vec3(0, 0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        return Vec3(-1, 0, 0)
    if held_keys['right arrow'] or held_keys['d']:
        return Vec3(1, 0, 0)
    return None

def step_snake():
    global snake, direction, pending_direction, score, move_interval, food

    inp = get_input_direction()
    if inp and (inp + direction).length() > 0.01:  # no reversing
        pending_direction = inp
    direction = pending_direction

    new_head = (snake[0][0] + int(direction.x), snake[0][1] + int(direction.z))

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return
    # self collision (tail cell will move away unless we just eat, so ignore tail)
    body_to_check = snake[:-1] if new_head != snake[-1] else snake
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)
    head_entity = make_snake_segment(new_head, head=True)
    segments.insert(0, head_entity)

    if new_head == food:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_SPEED, BASE_SPEED - score * 0.006)
        spawn_food()
    else:
        tail = snake.pop()
        tail_entity = segments.pop()
        destroy(tail_entity)

def update():
    global move_timer
    if not game_over:
        move_timer += time.dt
        if move_timer >= move_interval:
            move_timer = 0.0
            step_snake()
    # idle animations
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = world_pos(food).y + 0.15 + sin(time.time() * 4) * 0.15
    if segments and not game_over:
        segments[0].rotation_y += time.dt * 60

reset_game()
app.run()
