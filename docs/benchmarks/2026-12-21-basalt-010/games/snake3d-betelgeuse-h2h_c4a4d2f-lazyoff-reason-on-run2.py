from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 22, 20)
camera.rotation = (-55, 0, 0)
camera.fov = 50

# --- board ---
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.rgb(35, 85, 40))
wall_color = color.rgb(90, 90, 110)
wall_specs = [
    ((0, 0.5, GRID / 2 + 0.5),  (GRID + 2, 1, 1)),
    ((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1)),
    ((GRID / 2 + 0.5, 0.5, 0),  (1, 1, GRID)),
    ((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID)),
]
for pos, sc in wall_specs:
    Entity(model='cube', position=pos, scale=sc, color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.45, 0.42), scale=1.6, origin=(0, 0), color=color.white)
hint_text = Text(text='Arrows / WASD to steer  |  R to restart', position=(-0.45, -0.45),
                 scale=1.1, origin=(0, 0), color=color.rgb(200, 200, 200))
game_over_text = Text(text='GAME OVER — press R to restart', position=(0, 0), scale=2.2,
                      origin=(0, 0), color=color.red, hidden=True)

# --- game state ---
def grid_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

snake_cells = []
snake_entities = []
food = Entity(model='cube', scale=0.8, color=color.orange)
food_cell = (0, 0)

direction = (0, -1)
next_dir = (0, -1)
score = 0
move_interval = 0.18
move_timer = 0.0
game_over = False


def place_food():
    global food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    food_cell = random.choice(free)
    food.position = grid_pos(food_cell)


def make_segment(cell, is_head):
    ent = Entity(model='cube', scale=0.9, position=grid_pos(cell),
                 color=color.lime if is_head else color.green)
    return ent


def restart():
    global snake_cells, snake_entities, direction, next_dir, score
    global move_interval, move_timer, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_cells = [(10, 10), (10, 11), (10, 12)]
    for i, c in enumerate(snake_cells):
        snake_entities.append(make_segment(c, i == 0))
    direction = (0, -1)
    next_dir = (0, -1)
    score = 0
    move_interval = 0.18
    move_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.hide()
    place_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.show()


def step():
    global direction, next_dir, score, move_interval

    direction = next_dir
    hx = snake_cells[0][0] + direction[0]
    hz = snake_cells[0][1] + direction[1]
    new_head = (hx, hz)

    eating = (new_head == food_cell)

    # wall collision
    if hx < 0 or hx >= GRID or hz < 0 or hz >= GRID:
        end_game()
        return

    # self collision (tail cell is safe if not eating)
    body = snake_cells if eating else snake_cells[:-1]
    if new_head in body:
        end_game()
        return

    snake_cells.insert(0, new_head)
    head = make_segment(new_head, True)
    snake_entities.insert(0, head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.07, move_interval * 0.96)
        place_food()
    else:
        tail = snake_entities.pop()
        destroy(tail)

    for i, ent in enumerate(snake_entities):
        ent.animate_position(grid_pos(snake_cells[i]), duration=move_interval, curve=curve.linear)


def update():
    global move_timer
    if game_over:
        return
    food.y = 0.5 + sin(time.time() * 4) * 0.15
    food.rotation_y += 90 * time.dt
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()


def input(key):
    if key == 'r':
        restart()
        return
    if game_over:
        return
    moves = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in moves:
        nd = moves[key]
        if nd != (-direction[0], -direction[1]):
            global next_dir
            next_dir = nd


restart()
app.run()
