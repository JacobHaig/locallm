from ursina import *
import random

GRID = 20
BASE_STEP = 0.28      # seconds per step
MIN_STEP = 0.09
STEP_DECREASE = 0.012

app = Ursina(title='3D Snake')
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, 17)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# Board
floor = Entity(model='plane', scale=(GRID, 1, GRID), y=0, color=color.from_hex('#2f6f3e'))
wall_color = color.from_hex('#8b5a2b')
walls = [
    Entity(model='cube', scale=(GRID + 2, 1.5, 1), y=0.75, z=-GRID / 2 - 0.5, color=wall_color),
    Entity(model='cube', scale=(GRID + 2, 1.5, 1), y=0.75, z=GRID / 2 + 0.5, color=wall_color),
    Entity(model='cube', scale=(1, 1.5, GRID), y=0.75, x=-GRID / 2 - 0.5, color=wall_color),
    Entity(model='cube', scale=(1, 1.5, GRID), y=0.75, x=GRID / 2 + 0.5, color=wall_color),
]

food = Entity(model='cube', scale=0.9, color=color.red)

score_text = Text('', position=(-0.85, 0.44), origin=(0, 0), scale=1.6, color=color.white)
game_over_text = Text('', position=(0, 0), origin=(0, 0), scale=2.2,
                      color=color.red, visible=False)

snake = []
snake_entities = []
food_grid = (5, 5)
direction = (0, -1)
pending_dir = (0, -1)
score = 0
step_time = BASE_STEP
game_over = False
last_step_time = time.time()


def grid_pos(gx, gz):
    return Vec3(gx - (GRID - 1) / 2, 0.5, gz - (GRID - 1) / 2)


def spawn_food():
    global food_grid
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        return
    food_grid = random.choice(free)
    food.position = grid_pos(*food_grid)


def clear_snake_entities():
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()


def reset_game():
    global snake, direction, pending_dir, score, step_time, game_over, last_step_time
    clear_snake_entities()
    snake = [(10, 10), (10, 11), (10, 12)]
    direction = (0, -1)
    pending_dir = (0, -1)
    score = 0
    step_time = BASE_STEP
    game_over = False
    last_step_time = time.time()
    for i, (gx, gz) in enumerate(snake):
        e = Entity(model='cube', scale=0.95, position=grid_pos(gx, gz),
                   color=color.lime if i == 0 else color.from_hex('#1f9e1f'))
        snake_entities.append(e)
    spawn_food()
    game_over_text.visible = False
    update_score()


def update_score():
    score_text.text = f'Score: {score}'


def die():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.visible = True


def step():
    global direction, pending_dir, score, step_time, last_step_time

    # apply queued direction if not a reversal
    if (pending_dir[0] != -direction[0] or pending_dir[1] != -direction[1]):
        direction = pending_dir

    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        die()
        return

    eating = new_head == food_grid
    body_to_check = snake if eating else snake[:-1]

    # self collision
    if new_head in body_to_check:
        die()
        return

    snake.insert(0, new_head)
    if eating:
        score += 1
        step_time = max(MIN_STEP, step_time - STEP_DECREASE)
        update_score()
        spawn_food()
        # add a new segment entity for growth
        e = Entity(model='cube', scale=0.95, color=color.from_hex('#1f9e1f'))
        snake_entities.append(e)
    else:
        snake.pop()

    last_step_time = time.time()

    for i, (gx, gz) in enumerate(snake):
        snake_entities[i].position = grid_pos(gx, gz)
        snake_entities[i].color = color.lime if i == 0 else color.from_hex('#1f9e1f')


def handle_input():
    global pending_dir
    keys = held_keys
    if keys['up arrow'] or keys['w']:
        pending_dir = (0, -1)
    elif keys['down arrow'] or keys['s']:
        pending_dir = (0, 1)
    elif keys['left arrow'] or keys['a']:
        pending_dir = (-1, 0)
    elif keys['right arrow'] or keys['d']:
        pending_dir = (1, 0)


def update():
    global last_step_time
    if held_keys['r'] and game_over:
        reset_game()
        return
    if game_over:
        return
    handle_input()
    if time.time() - last_step_time >= step_time:
        step()


reset_game()
app.run()
