from ursina import *
import random
import math

GRID_SIZE = 20
BASE_DELAY = 0.20
MIN_DELAY = 0.06
BOARD_HALF = GRID_SIZE / 2.0

app = Ursina()
window.title = 'Snake'
window.color = color.dark_gray

camera.position = (0, 20, -17)
camera.look_at(0, 0, 0)

# Board
Entity(model='plane', scale=(GRID_SIZE, GRID_SIZE), color=color.dark_gray, position=(0, 0, 0))
for i in range(GRID_SIZE + 1):
    b = i - BOARD_HALF
    Entity(model='cube', scale=(0.035, 0.02, GRID_SIZE), position=(b, 0.01, 0), color=color.gray)
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.035), position=(0, 0.01, b), color=color.gray)
for sx in (-1, 1):
    Entity(model='cube', scale=(0.5, 0.6, GRID_SIZE + 0.5), position=(sx * (BOARD_HALF + 0.25), 0.3, 0), color=color.light_gray)
    Entity(model='cube', scale=(GRID_SIZE + 0.5, 0.6, 0.5), position=(0, 0.3, sx * (BOARD_HALF + 0.25)), color=color.light_gray)

score_text = Text(text='Score: 0', position=(-0.82, 0.40), scale=2, origin=(-0.5, 0.5), color=color.white)
over_text = Text(text='', position=(0, 0.05), scale=3, origin=(0, 0), color=color.red, visible=False)

positions = []
snake_meshes = []
food = None
food_pos = None
current_dir = (1, 0)
pending_dir = (1, 0)
score = 0
eats = 0
step_delay = BASE_DELAY
step_timer = 0.0
anim_t = 0.0
game_over = False


def world_pos(cell):
    return (cell[0] - BOARD_HALF + 0.5, 0.45, cell[1] - BOARD_HALF + 0.5)


def update_score_text():
    score_text.text = f'Score: {score}'


def refresh_snake():
    for i, mesh in enumerate(snake_meshes):
        mesh.position = world_pos(positions[i])
        mesh.color = color.green if i == 0 else color.dark_green


def spawn_food():
    global food_pos, food, game_over
    free = [(c, r) for c in range(GRID_SIZE) for r in range(GRID_SIZE) if (c, r) not in positions]
    if not free:
        game_over = True
        food_pos = None
        if food:
            food.visible = False
        over_text.text = 'You win! Press R to restart'
        over_text.visible = True
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', color=color.orange, scale=0.8, position=world_pos(food_pos))
    else:
        food.visible = True
        food.position = world_pos(food_pos)


def reset():
    global positions, snake_meshes, current_dir, pending_dir
    global score, eats, step_delay, step_timer, game_over, food_pos
    for mesh in snake_meshes:
        mesh.destroy()
    snake_meshes = []
    positions = [(10, 10), (9, 10), (8, 10)]
    current_dir = (1, 0)
    pending_dir = (1, 0)
    score = 0
    eats = 0
    step_delay = BASE_DELAY
    step_timer = 0.0
    game_over = False
    for cell in positions:
        snake_meshes.append(Entity(model='cube', color=color.dark_green, scale=0.86, position=world_pos(cell)))
    spawn_food()
    refresh_snake()
    update_score_text()
    over_text.visible = False


def step():
    global positions, snake_meshes, current_dir, pending_dir, score, eats
    global step_delay, game_over
    if pending_dir != (-current_dir[0], -current_dir[1]):
        current_dir = pending_dir
    pending_dir = current_dir

    head = positions[0]
    new_head = (head[0] + current_dir[0], head[1] + current_dir[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        over_text.text = f'Game Over - Score: {score} - press R'
        over_text.visible = True
        return

    eating = (new_head == food_pos)
    if eating:
        if new_head in positions:
            game_over = True
            over_text.text = f'Game Over - Score: {score} - press R'
            over_text.visible = True
            return
        positions.insert(0, new_head)
        snake_meshes.insert(0, Entity(model='cube', color=color.green, scale=0.86, position=world_pos(new_head)))
        score += 1
        eats += 1
        step_delay = max(MIN_DELAY, BASE_DELAY - eats * 0.008)
        update_score_text()
        spawn_food()
        refresh_snake()
    else:
        if new_head in positions[:-1]:
            game_over = True
            over_text.text = f'Game Over - Score: {score} - press R'
            over_text.visible = True
            return
        positions.insert(0, new_head)
        positions.pop()
        snake_meshes.pop().destroy()
        snake_meshes.insert(0, Entity(model='cube', color=color.green, scale=0.86, position=world_pos(new_head)))
        refresh_snake()


def input(key):
    global pending_dir
    if key == 'r':
        reset()
        return
    mapping = {
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    d = mapping.get(key)
    if d is not None and not game_over:
        if d != (-current_dir[0], -current_dir[1]):
            pending_dir = d


def update():
    global step_timer, anim_t
    if not game_over:
        step_timer += time.dt
        if step_timer >= step_delay:
            step_timer = 0.0
            step()
    anim_t += time.dt
    if food and food.visible:
        food.rotation_y += time.dt * 2.5
        food.y = 0.45 + math.sin(anim_t * 4.0) * 0.12


reset()
app.run()
