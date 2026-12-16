from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

# ---------- Board ----------
def world_pos(cell):
    return Vec3((cell[0] - GRID / 2 + 0.5) * CELL, 0.5, (cell[1] - GRID / 2 + 0.5) * CELL)

ground = Entity(model='plane', scale=(GRID, 1, GRID), y=0,
                texture='white_cube', color=color.rgb(40, 80, 45))

# checker overlay for readability
for gx in range(GRID):
    for gz in range(GRID):
        if (gx + gz) % 2 == 0:
            Entity(model='quad', scale=(CELL, CELL), position=world_pos((gx, gz)) + Vec3(0, -0.49, 0),
                   rotation=(90, 0, 0), color=color.rgb(50, 95, 55))

# border walls
wall_color = color.rgb(120, 90, 60)
for x, y, s in [(0, GRID / 2, (GRID + 1, 1, 0.5)), (0, -GRID / 2, (GRID + 1, 1, 0.5)),
                (GRID / 2, 0, (0.5, 1, GRID + 1)), (-GRID / 2, 0, (0.5, 1, GRID + 1))]:
    Entity(model='cube', scale=s, position=(x, 0.5, y), color=wall_color)

# ---------- Camera ----------
camera.position = (0, 22, 17)
camera.look_at(Vec3(0, 0, 0))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2,
                      color=color.rgb(255, 60, 60), background=True)
hint_text = Text(text='WASD / Arrows to steer - R to restart', position=(0, -0.45),
                 origin=(0, 0), scale=1, color=color.gray)

# ---------- Game state ----------
snake = []
snake_entities = []
food = None
food_entity = None
current_dir = (1, 0)
dir_queue = []
game_over = False
score = 0
step_timer = 0.0
step_interval = 0.28

HEAD_COLOR = color.rgb(60, 220, 90)
BODY_COLOR = color.rgb(30, 160, 70)


def make_cube(cell, col):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9), position=world_pos(cell), color=col)


def spawn_food():
    global food, food_entity
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game()
        return
    food = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = make_cube(food, color.rgb(230, 60, 60))


def restart():
    global snake, snake_entities, current_dir, dir_queue, game_over, score, step_timer, step_interval
    for e in snake_entities:
        destroy(e)
    snake = [(GRID // 2, GRID // 2 - i) for i in range(3)]
    snake_entities = [make_cube(c, HEAD_COLOR if i == 0 else BODY_COLOR) for i, c in enumerate(snake)]
    current_dir = (0, 1)
    dir_queue = []
    game_over = False
    score = 0
    step_timer = 0.0
    step_interval = 0.28
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    game_over_text.enabled = True


def queue_dir(d):
    last = dir_queue[-1] if dir_queue else current_dir
    if d[0] == -last[0] and d[1] == -last[1]:
        return
    if len(dir_queue) < 3:
        dir_queue.append(d)


def step():
    global food, current_dir, score, step_interval
    if dir_queue:
        nd = dir_queue.pop(0)
        if not (nd[0] == -current_dir[0] and nd[1] == -current_dir[1]):
            current_dir = nd

    hx, hy = snake[0]
    nx, ny = hx + current_dir[0], hy + current_dir[1]

    if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in snake:
        end_game()
        return

    new_head = (nx, ny)
    snake.insert(0, new_head)
    snake_entities.insert(0, make_cube(new_head, HEAD_COLOR))

    if new_head == food:
        score += 1
        score_text.text = f'Score: {score}'
        step_interval = max(0.07, 0.28 - score * 0.006)
        spawn_food()
    else:
        snake.pop()
        destroy(snake_entities.pop())

    # refresh body colors/positions (head stays first)
    if len(snake_entities) > 1:
        snake_entities[1].color = BODY_COLOR
    for i, e in enumerate(snake_entities):
        e.position = world_pos(snake[i])


def input(key):
    if key in ('up arrow', 'w'):
        queue_dir((0, -1))
    elif key in ('down arrow', 's'):
        queue_dir((0, 1))
    elif key in ('left arrow', 'a'):
        queue_dir((-1, 0))
    elif key in ('right arrow', 'd'):
        queue_dir((1, 0))
    elif key == 'r':
        restart()


def update():
    global step_timer
    if food_entity:
        food_entity.rotation.y += 90 * time.dt
        food_entity.y = world_pos(food).y + 0.15 * sin(time.time() * 4)
    if game_over:
        return
    step_timer += time.dt
    if step_timer >= step_interval:
        step_timer -= step_interval
        step()


restart()
app.run()
