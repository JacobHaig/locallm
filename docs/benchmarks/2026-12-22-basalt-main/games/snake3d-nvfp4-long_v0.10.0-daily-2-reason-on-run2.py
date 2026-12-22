from ursina import *
import random

GRID_SIZE = 20
HALF = GRID_SIZE / 2.0

app = Ursina()
window.title = '3D Snake'
window.borderless = False

EditorCamera()
camera.position = (0, 24, -20)
camera.rotation = (50, 0, 0)

# Lighting / background
Sky(color=color.rgb(25, 30, 60))

def grid_pos(i, j):
    # i, j in range 0..GRID_SIZE-1 -> world coords centered on origin
    return (i - HALF + 0.5, 0.5, j - HALF + 0.5)

# Board
board = Entity(model='cube', scale=(GRID_SIZE, 0.2, GRID_SIZE),
               y=-0.1, color=color.rgb(40, 90, 50),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

# Checker pattern overlay (subtle grid)
for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(i - HALF + 0.5, 0.01, j - HALF + 0.5),
                   color=color.rgb(50, 110, 60))

# Walls
wall_color = color.rgb(120, 80, 40)
Entity(model='cube', scale=(GRID_SIZE + 1, 1.4, 0.5),
       position=(0, 0.7, -HALF - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 1, 1.4, 0.5),
       position=(0, 0.7, HALF + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1.4, GRID_SIZE + 1),
       position=(-HALF - 0.25, 0.7, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.4, GRID_SIZE + 1),
       position=(HALF + 0.25, 0.7, 0), color=wall_color)

# Snake head
head = Entity(model='cube', scale=0.9, color=color.rgb(255, 200, 0))

body_segments = []   # list of Entity
snake = []           # list of (i, j), head first
direction = (1, 0)   # (di, dj)
pending_direction = direction

# Food
food = Entity(model='cube', scale=0.8, color=color.red)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.6, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38),
                  scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.rgb(255, 60, 60), anchor='center',
                      enabled=False)
help_text = Text(text='Arrows / WASD to steer  |  R to restart',
                 position=(-0.85, -0.45), scale=1.0, color=color.gray)

# Game state
alive = True
score = 0
move_interval = 0.18      # seconds per step
min_interval = 0.06
move_timer = 0.0


def reset_game():
    global alive, score, move_interval, move_timer, direction, pending_direction
    global snake, body_segments

    for e in body_segments:
        destroy(e)
    body_segments.clear()

    start_i, start_j = GRID_SIZE // 2, GRID_SIZE // 2
    snake = [(start_i, start_j), (start_i - 1, start_j), (start_i - 2, start_j)]
    direction = (1, 0)
    pending_direction = direction
    score = 0
    alive = True
    move_interval = 0.18
    move_timer = 0.0

    head.position = grid_pos(*snake[0])
    head.color = color.rgb(255, 200, 0)
    head.rotation = (0, 0, 0)

    for k, (i, j) in enumerate(snake[1:]):
        e = Entity(model='cube', scale=0.9,
                   color=color.lerp(color.green, color.rgb(0, 90, 0),
                                    k / max(1, len(snake) - 1)))
        e.position = grid_pos(i, j)
        body_segments.append(e)

    spawn_food()
    game_over_text.enabled = False
    update_ui()


def occupied_cells():
    return set(snake)


def spawn_food():
    free = [(i, j) for i in range(GRID_SIZE) for j in range(GRID_SIZE)
            if (i, j) not in occupied_cells()]
    if not free:
        # Board full - player wins
        end_game()
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True
        return
    cell = random.choice(free)
    food.position = grid_pos(*cell)
    food.rotation_y = 0


def update_ui():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {(0.18 - move_interval) * 100:.0f}%'


def end_game():
    global alive
    alive = False
    head.color = color.rgb(180, 40, 40)
    food.enabled = False
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def step():
    global direction, pending_direction, snake, score, move_interval

    direction = pending_direction
    di, dj = direction
    hi, hj = snake[0]
    ni, nj = hi + di, hj + dj

    # Wall collision
    if ni < 0 or ni >= GRID_SIZE or nj < 0 or nj >= GRID_SIZE:
        end_game()
        return

    new_head = (ni, nj)

    # Self collision (tail will move away unless growing, but keep it simple:
    # exclude current tail if not eating)
    eating = False
    if food.enabled and abs(new_head[0] - round(food.position.x - 0.5 + HALF - 0.5)) == 0:
        pass  # placeholder, real check below

    # Proper food check using grid coords from food position
    fx = int(food.position.x + HALF - 0.5)
    fj = int(food.position.z + HALF - 0.5)
    eating = food.enabled and (ni, nj) == (fx, fj)

    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    # Move snake
    snake.insert(0, new_head)
    head.position = grid_pos(*new_head)

    if eating:
        # Grow: add a new segment at old tail position
        tail = snake[-1]
        k = len(snake) - 1
        e = Entity(model='cube', scale=0.9,
                   color=color.lerp(color.green, color.rgb(0, 90, 0),
                                    min(1.0, k / 40.0)))
        e.position = grid_pos(*tail)
        body_segments.append(e)
        food.enabled = False
        score += 1
        move_interval = max(min_interval, move_interval - 0.008)
        spawn_food()
        food.enabled = True
        update_ui()
    else:
        # Remove tail
        old_tail = snake.pop()
        if body_segments:
            seg = body_segments.pop()
            destroy(seg)

    # Move body segments to match snake positions
    for idx, e in enumerate(body_segments):
        if idx + 1 < len(snake):
            e.animate_position(grid_pos(*snake[idx + 1]), duration=move_interval * 0.8)


def input(key):
    global pending_direction, direction

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            pending_direction = (1, 0)
    elif key == 'r':
        food.enabled = True
        reset_game()


def update():
    global move_timer
    if not alive:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()
    # Food idle animation
    food.rotation_y += 90 * time.dt
    food.y = 0.5 + 0.15 * abs(sin(time.time * 3))


reset_game()
app.run()
