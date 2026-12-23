from ursina import *
import random
import math

app = Ursina()

# ---------------- constants ----------------
GRID = 20
HALF = GRID / 2
START_INTERVAL = 0.22
MIN_INTERVAL = 0.06
SPEED_STEP = 0.008

# ---------------- camera ----------------
camera.position = (0, 20, -13)
camera.look_at(Vec3(0, 0, 0))

# ---------------- lights ----------------
DirectionalLight(direction=(1, -1, -0.5), intensity=0.7)
AmbientLight(color=color.rgba(0.45, 0.45, 0.55, 1))

# ---------------- board ----------------
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(18, 22, 34))

line_color = color.rgb(38, 46, 66)
for i in range(1, GRID):
    z = i - HALF
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.005, z), color=line_color)
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(z, 0.005, 0), color=line_color)

border_color = color.rgb(0, 210, 190)
Entity(model='cube', scale=(GRID + 0.6, 0.5, 0.35), position=(0, 0.25, HALF + 0.175), color=border_color)
Entity(model='cube', scale=(GRID + 0.6, 0.5, 0.35), position=(0, 0.25, -HALF - 0.175), color=border_color)
Entity(model='cube', scale=(0.35, 0.5, GRID + 0.6), position=(HALF + 0.175, 0.25, 0), color=border_color)
Entity(model='cube', scale=(0.35, 0.5, GRID + 0.6), position=(-HALF - 0.175, 0.25, 0), color=border_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.45, 0.45), scale=1.8,
                  color=color.white, origin=(0, 0))
hint_text = Text(text='Arrow keys / WASD steer   |   R restarts', position=(0, -0.46),
                 scale=1.1, color=color.rgb(150, 160, 180), origin=(0.5, 0.5))
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.1), scale=2.6,
                      color=color.rgb(255, 80, 80), origin=(0.5, 0.5),
                      background=True, background_color=color.rgba(0, 0, 0, 0.55))
game_over_text.visible = False

# ---------------- state ----------------
snake = []
snake_meshes = []
direction = (1, 0)
pending_dir = (1, 0)
food_pos = (0, 0)
score = 0
playing = False
move_interval = START_INTERVAL
move_timer = 0.0

food_mesh = Entity(model='cube', color=color.rgb(255, 70, 70),
                   emissive_color=color.rgb(190, 20, 20),
                   scale=(0.7, 0.7, 0.7))


def cell_pos(cell):
    return Vec3(cell[0] - HALF + 0.5, 0, cell[1] - HALF + 0.5)


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in snake]
    if not free:
        return (0, 0)
    return random.choice(free)


def apply_snake_style():
    for i, m in enumerate(snake_meshes):
        m.position = cell_pos(snake[i]) + Vec3(0, 0.4, 0)
        if i == 0:
            m.color = color.rgb(140, 255, 170)
            m.scale = (0.92, 0.92, 0.92)
        else:
            m.color = color.rgb(45, 200, 95)
            m.scale = (0.8, 0.8, 0.8)


def reset():
    global snake, direction, pending_dir, score, playing, move_interval, move_timer, food_pos
    for m in snake_meshes:
        destroy(m)
    snake_meshes = []
    snake = [(8, 9), (7, 9), (6, 9)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    move_interval = START_INTERVAL
    move_timer = 0.0
    playing = True
    update_score()
    game_over_text.visible = False
    food_pos = spawn_food()
    food_mesh.position = cell_pos(food_pos) + Vec3(0, 0.45, 0)
    for seg in snake:
        m = Entity(model='cube', scale=(0.8, 0.8, 0.8))
        snake_meshes.append(m)
    apply_snake_style()


def end_game():
    global playing
    playing = False
    game_over_text.visible = True


def step():
    global direction, snake, score, move_interval, food_pos
    direction = pending_dir
    hx, hy = snake[0]
    new_head = (hx + direction[0], hy + direction[1])

    # wall collision
    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        end_game()
        return

    eating = (new_head == food_pos)
    # tail cell is vacated unless we eat, so it is not a collision
    body = snake if eating else snake[:-1]
    if new_head in body:
        end_game()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        move_interval = max(MIN_INTERVAL, START_INTERVAL - score * SPEED_STEP)
        update_score()
        food_pos = spawn_food()
        food_mesh.position = cell_pos(food_pos) + Vec3(0, 0.45, 0)
        snake_meshes.append(Entity(model='cube', scale=(0.8, 0.8, 0.8)))
    else:
        snake.pop()
        destroy(snake_meshes.pop())

    apply_snake_style()


def input(key):
    global pending_dir
    if key == 'r' or key == 'R':
        reset()
        return
    if not playing:
        return
    moves = {
        'up arrow': (0, 1), 'w': (0, 1), 'W': (0, 1),
        'down arrow': (0, -1), 's': (0, -1), 'S': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0), 'A': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0), 'D': (1, 0),
    }
    new_dir = moves.get(key)
    if new_dir and new_dir != (-pending_dir[0], -pending_dir[1]) \
              and new_dir != (-direction[0], -direction[1]):
        pending_dir = new_dir


def update():
    global move_timer
    if playing:
        move_timer += time.dt
        while move_timer >= move_interval:
            move_timer -= move_interval
            step()
            if not playing:
                move_timer = 0
                break
    food_mesh.y = 0.45 + math.sin(time.time() * 4) * 0.12
    food_mesh.rotation_y += time.dt * 2.5


reset()
app.run()
