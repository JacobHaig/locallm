from ursina import *
import random

app = Ursina()

grid_size = 20
cell_size = 1.0
center = grid_size / 2.0

# --- Camera (angled top-down view) and lighting ---
camera = Camera()
camera.position = Vector3(0, 22, 22)
camera.rotation = (25, 0, 0)
Lights()
DirectionalLight(color=color.white, intensity=0.7,
                 position=(10, 25, 10), rotation=(35, -20, 0))
AmbientLight(intensity=0.4)

# --- Ground and board border ---
ground = Entity(model='box', scale=(grid_size + 2, 0.2, grid_size + 2),
                position=(0, -0.2, 0), color=color(0.3, 0.3, 0.35))
edge = color(0.15, 0.15, 0.2)
b1 = Entity(model='box', scale=(grid_size, 0.2, 1),  position=(0, 0.1, -center - 0.5), color=edge)
b2 = Entity(model='box', scale=(grid_size, 0.2, 1), position=(0, 0.1, center + 0.5), color=edge)
b3 = Entity(model='box', scale=(1, 0.2, grid_size),  position=(-center - 0.5, 0.1, 0), color=edge)
b4 = Entity(model='box', scale=(1, 0.2, grid_size),  position=(center + 0.5, 0.1, 0), color=edge)

# --- Game state ---
snake = []
direction = Vector3(1, 0, 0)
next_direction = Vector3(1, 0, 0)
food = Entity(model='cube', color=color.red, scale=(cell_size, cell_size, cell_size),
              position=(0, cell_size / 2, 0))
score = 0
step_time = 0.15
last_move_time = 0
game_over = False
game_over_label = None

score_label = Text(text='Score: 0', position=(-0.375, 0.9, -1), origin_mode='center',
                   scale=1.5, color=color.white)

# Start snake (moving +x)
snake.append(Entity(model='cube', color=color.green, scale=(cell_size, cell_size, cell_size),
                    position=(1, cell_size / 2, 1)))
snake.append(Entity(model='cube', color=color.green, scale=(cell_size, cell_size, cell_size),
                    position=(2, cell_size / 2, 1)))
snake.append(Entity(model='cube', color=color.green, scale=(cell_size, cell_size, cell_size),
                    position=(3, cell_size / 2, 1)))
food.visible = True


def random_free_cell():
    while True:
        x = random.randint(0, grid_size - 1)
        z = random.randint(0, grid_size - 1)
        pos = (x - center, 0, z - center)
        if pos not in [e.position for e in snake] and pos != food.position:
            return pos


def spawn_food():
    food.position = random_free_cell()


def trigger_game_over():
    global game_over
    game_over = True
    food.visible = False
    if game_over_label is None:
        game_over_label = Text('Game Over!\nPress R to restart',
                               position=(0, -0.45, -1), origin_mode='center',
                               scale=2.5, color=color.yellow)


def move_snake():
    global snake, direction, score, step_time
    # Body segments follow the previous one
    for i in range(len(snake) - 1, 0, -1):
        snake[i].position = snake[i - 1].position
    head = snake[0]
    new_pos = (
        head.position.x + direction.x * cell_size,
        head.position.y,
        head.position.z + direction.z * cell_size,
    )
    # Wall collision
    if not (0 <= new_pos.x < grid_size and 0 <= new_pos.z < grid_size):
        trigger_game_over()
        return
    # Self collision (exclude tail, which is about to move away)
    if new_pos in [e.position for e in snake[:-1]]:
        trigger_game_over()
        return
    # Eat food
    if new_pos == food.position:
        score += 1
        score_label.text = f'Score: {score}'
        step_time = max(0.05, step_time - 0.003)  # gradually speed up
        spawn_food()
    new_head = Entity(model='cube', color=color.green,
                      scale=(cell_size, cell_size, cell_size), position=new_pos)
    snake.insert(0, new_head)


def check_input():
    global next_direction
    key_map = {
        'up': Vector3(0, 0, 1), 'down': Vector3(0, 0, -1),
        'left': Vector3(-1, 0, 0), 'right': Vector3(1, 0, 0),
        'w': Vector3(0, 0, 1), 's': Vector3(0, 0, -1),
        'a': Vector3(-1, 0, 0), 'd': Vector3(1, 0, 0),
    }
    for k, v in key_map.items():
        if key[k]:
            # Prevent reversing directly into itself
            if v.x == -direction.x and v.z == -direction.z:
                continue
            next_direction = v
            break


def restart():
    global snake, direction, next_direction, score, step_time, game_over, food
    snake.clear()
    for i in range(3):
        snake.append(Entity(model='cube', color=color.green,
                            scale=(cell_size, cell_size, cell_size),
                            position=(1 + i * cell_size, cell_size / 2, 1)))
    direction = Vector3(1, 0, 0)
    next_direction = Vector3(1, 0, 0)
    score = 0
    score_label.text = 'Score: 0'
    step_time = 0.15
    food.visible = True
    food.position = random_free_cell()
    game_over = False
    if game_over_label is not None:
        destroy(game_over_label)
        game_over_label = None


def update(time, dt):
    check_input()
    if game_over:
        if key['r']:
            restart()
        return
    if time - last_move_time >= step_time:
        last_move_time = time
        move_snake()


app.run()
