from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

cam = Camera(position=(0, 26, -22), field_of_view=55)
cam.look_at(Vec3(0, 0, 0))

# board
Entity(model='plane', scale=(GRID, GRID), position=(0, 0, 0), color=color.rgb(35, 85, 35))
# checker pattern
for x in range(GRID):
    for y in range(GRID):
        if (x + y) % 2 == 0:
            Entity(model='plane', scale=0.98,
                   position=(x - GRID / 2 + 0.5, 0.01, y - GRID / 2 + 0.5),
                   color=color.rgb(45, 100, 45))
# walls
wall_data = [((0, 0.25, GRID / 2 + 0.25), (GRID + 1, 0.5, 0.5)),
             ((0, 0.25, -GRID / 2 - 0.25), (GRID + 1, 0.5, 0.5)),
             ((GRID / 2 + 0.25, 0.25, 0), (0.5, 0.5, GRID + 1)),
             ((-GRID / 2 - 0.25, 0.25, 0), (0.5, 0.5, GRID + 1))]
for pos, scl in wall_data:
    Entity(model='cube', position=pos, scale=scl, color=color.gray)

score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white, parent=camera)
msg_text = Text(text='', position=(0, 0.05), scale=3, origin=(0, 0), color=color.red, parent=camera)

snake = []
snake_entities = []
food = None
food_pos = None
direction = (1, 0)
pending_dir = None
score = 0
game_over = False
move_timer = 0.0


def cell_to_world(x, y):
    return Vec3(x - GRID / 2 + 0.5, 0.45, y - GRID / 2 + 0.5)


def spawn_food():
    global food, food_pos
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game('YOU WIN!')
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.red)
    food.position = cell_to_world(*food_pos)


def add_segment():
    e = Entity(model='cube', scale=0.9, color=color.green)
    snake_entities.append(e)
    return e


def end_game(msg):
    global game_over
    game_over = True
    msg_text.text = msg + '\nPress R to restart'


def start():
    global snake, direction, pending_dir, score, game_over, move_timer, food
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    for i, (x, y) in enumerate(snake):
        e = add_segment()
        e.position = cell_to_world(x, y)
        if i == 0:
            e.color = color.lime
    direction = (1, 0)
    pending_dir = None
    score = 0
    game_over = False
    move_timer = 0
    msg_text.text = ''
    spawn_food()


def get_input():
    global pending_dir
    d = None
    if held_keys['w'] or held_keys['up arrow']:
        d = (0, 1)
    elif held_keys['s'] or held_keys['down arrow']:
        d = (0, -1)
    elif held_keys['a'] or held_keys['left arrow']:
        d = (-1, 0)
    elif held_keys['d'] or held_keys['right arrow']:
        d = (1, 0)
    if d:
        # reject 180-degree reversal
        if (d[0] + direction[0], d[1] + direction[1]) != (0, 0):
            pending_dir = d


def step():
    global score
    direction = pending_dir if pending_dir else direction
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]
    if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in snake[:-1]:
        end_game('GAME OVER!')
        return
    eating = (nx, ny) == food_pos
    snake.insert(0, (nx, ny))
    if eating:
        score += 1
        add_segment()
        spawn_food()
    else:
        snake.pop()
    for e, (x, y) in zip(snake_entities, snake):
        e.position = cell_to_world(x, y)
    snake_entities[0].color = color.lime
    if len(snake_entities) > 1:
        snake_entities[-1].color = color.green


def update():
    global move_timer
    if held_keys['r'] and game_over:
        start()
        return
    if game_over:
        return

    get_input()

    if food:
        food.rotation_y += time.dt * 120
        food.position.y = 0.45 + abs(sin(time.time() * 4)) * 0.15

    move_timer += time.dt
    interval = max(0.07, 0.25 - score * 0.008)
    if move_timer >= interval:
        move_timer = 0
        step()

    score_text.text = f'Score: {score}'


start()
app.run()
