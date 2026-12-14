from ursina import *
import random

# --- Setup ---
app = Ursina()
window.title = '3D Snake'
window.borderless = False

GRID = 20  # 20x20 board

def cell_to_world(x, z):
    return Vec3(x - (GRID - 1) / 2.0, 0, z - (GRID - 1) / 2.0)

# Camera looking down at an angle
camera.position = (0, 26, -24)
camera.rotation = (50, 0, 0)

# Floor
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.5, 0),
               color=color.new(color.rgb(40, 90, 40), 0))

# Walls
wall_color = color.rgb(120, 120, 120)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.0, -GRID / 2.0 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.0,  GRID / 2.0 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(-GRID / 2.0 - 0.5, 0.0, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 1), position=( GRID / 2.0 + 0.5, 0.0, 0), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0),
                      origin=(0, 0), scale=3, color=color.red, enabled=False)

# --- Game state ---
snake = []
snake_entities = []
direction = (1, 0)
pending_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0

def base_interval():
    return max(0.07, 0.22 - 0.008 * score)

def spawn_food():
    global food
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        return
    cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red)
    food.position = cell_to_world(cell[0], cell[1]) + Vec3(0, 0, 0)
    food.y = 0

def reset_game():
    global snake, snake_entities, direction, pending_direction, score
    global game_over, move_timer, food
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    game_over_text.enabled = False
    for i, cell in enumerate(snake):
        col = color.lime if i == 0 else color.green
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=cell_to_world(cell[0], cell[1]), color=col)
        e.y = 0
        snake_entities.append(e)
    if food is None:
        food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red)
    food.position = cell_to_world(0, 0)
    spawn_food()
    score_text.text = f'Score: {score}'

def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True

def do_move():
    global snake, snake_entities, direction, score, food
    direction = pending_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return

    # self collision
    if new_head in snake:
        end_game()
        return

    snake.insert(0, new_head)
    head_entity = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                         position=cell_to_world(new_head[0], new_head[1]), color=color.lime)
    head_entity.y = 0
    snake_entities.insert(0, head_entity)

    if new_head == (int(food.position.x + (GRID - 1) / 2.0),
                    int(food.position.z + (GRID - 1) / 2.0)):
        score += 1
        score_text.text = f'Score: {score}'
        tail = snake[-1]
        tail_entity = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                             position=cell_to_world(tail[0], tail[1]), color=color.green)
        tail_entity.y = 0
        snake_entities.append(tail_entity)
        spawn_food()
    else:
        removed = snake.pop()
        destroy(snake_entities.pop())

def update():
    global move_timer, pending_direction

    # input
    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            pending_direction = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            pending_direction = (1, 0)

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= base_interval():
        move_timer = 0.0
        do_move()

def input(key):
    if key == 'r':
        reset_game()

reset_game()
app.run()
