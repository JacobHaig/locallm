from ursina import *
import random

# ------------------------- Settings -------------------------
GRID = 20                  # 20x20 board
HALF = (GRID - 1) / 2.0    # cell (0,0) -> world (-9.5, 0, -9.5)
BASE_INTERVAL = 0.25       # seconds per snake step at score 0
MIN_INTERVAL = 0.08        # fastest allowed step time
SPEEDUP_PER_FOOD = 0.01    # how much faster each food makes the game

app = Ursina(title='3D Snake', fullscreen=False, vsync=True)

# ------------------------- World -------------------------
scene.background_color = color.rgb(18, 22, 30)

grid_color = color.rgb(60, 70, 95)
for i in range(GRID + 1):
    o = -GRID / 2 + i
    Entity(model='cube', scale=(0.05, 0.05, GRID), position=(o, 0.03, 0), color=grid_color)
    Entity(model='cube', scale=(GRID, 0.05, 0.05), position=(0, 0.03, o), color=grid_color)

wall_color = color.rgb(150, 75, 75)
wall_off = GRID / 2 + 0.25
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -wall_off), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, wall_off), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-wall_off, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(wall_off, 0.5, 0), color=wall_color)

# camera above and behind the board, tilted down towards it
camera.position = (0, 20, -14)
camera.rotation = (55, 0, 0)

# ------------------------- Objects -------------------------
food_mesh = Entity(model='cube', scale=0.8, color=color.red, position=(0, 0.4, 0))
snake_meshes = []

# ------------------------- UI -------------------------
score_text = Text(text='Score: 0', position=(-0.35, 0.45), scale=1.6,
                  color=color.white, layer='UI')
speed_text = Text(text='', position=(-0.35, 0.38), scale=1.1,
                  color=color.gray, layer='UI')
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.red, layer='UI')
game_over_text.enabled = False

# ------------------------- State -------------------------
snake = []
snake_direction = (1, 0)   # (dx, dz) of the head
turn_queue = []
food_pos = (0, 0)
score = 0
move_timer = 0.0
game_over = False


# ------------------------- Helpers -------------------------
def spawn_food():
    global food_pos
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game('YOU WIN!')
        return
    food_pos = random.choice(free)
    food_mesh.position = (food_pos[0] - HALF, 0.4, food_pos[1] - HALF)


def refresh_snake_meshes():
    while len(snake_meshes) > len(snake):
        destroy(snake_meshes.pop())
    while len(snake_meshes) < len(snake):
        snake_meshes.append(Entity(model='cube', scale=0.9))
    for i, cell in enumerate(snake):
        mesh = snake_meshes[i]
        mesh.position = (cell[0] - HALF, 0.45, cell[1] - HALF)
        mesh.color = color.lime if i == 0 else color.green


def current_interval():
    return max(MIN_INTERVAL, BASE_INTERVAL - score * SPEEDUP_PER_FOOD)


def end_game(message):
    global game_over
    game_over = True
    game_over_text.text = message + '\n\nPress R to restart'
    game_over_text.enabled = True


def restart():
    global snake, snake_direction, turn_queue, score, move_timer, game_over
    snake = [(10, 10), (9, 10), (8, 10)]
    snake_direction = (1, 0)
    turn_queue = []
    score = 0
    move_timer = 0.0
    game_over = False
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    spawn_food()
    refresh_snake_meshes()


def try_turn(new_dir):
    last = turn_queue[-1] if turn_queue else snake_direction
    if new_dir == last:
        return
    if new_dir[0] == -last[0] and new_dir[1] == -last[1]:
        return  # ignore 180 degree reversal
    if len(turn_queue) < 2:
        turn_queue.append(new_dir)


def step():
    global snake_direction, score
    if turn_queue:
        snake_direction = turn_queue.pop(0)

    dx, dz = snake_direction
    hx, hz = snake[0]
    new_head = (hx + dx, hz + dz)
    nx, nz = new_head

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game('GAME OVER - you hit a wall!')
        return

    eating = (new_head == food_pos)
    body = snake if eating else snake[:-1]
    if new_head in body:
        end_game('GAME OVER - you hit yourself!')
        return

    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        speed_text.text = 'Speed: {:.1f} steps/s'.format(1 / current_interval())
        spawn_food()
    else:
        snake.pop()
    refresh_snake_meshes()


# ------------------------- Input -------------------------
def input(key):
    if game_over:
        if key == 'r':
            restart()
        return
    if key in ('up arrow', 'w'):
        try_turn((0, 1))
    elif key in ('down arrow', 's'):
        try_turn((0, -1))
    elif key in ('left arrow', 'a'):
        try_turn((-1, 0))
    elif key in ('right arrow', 'd'):
        try_turn((1, 0))


# ------------------------- Main loop -------------------------
def update():
    if game_over:
        return
    food_mesh.rotation_y += 120 * time.dt
    move_timer += time.dt
    if move_timer >= current_interval():
        move_timer = 0.0
        step()


restart()
app.run()
