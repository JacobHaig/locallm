import random
from ursina import *

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.borderless = False
scene.background.color = color.rgb(15, 15, 35)

# ---------------- Camera ----------------
camera.position = (0, 24, 20)
camera.rotation = (55, 0, 0)

# ---------------- Board visuals ----------------
floor = Entity(model='cube', position=(0, -0.1, 0), scale=(GRID + 1, 0.2, GRID + 1), color=color.rgb(60, 120, 60))

# checker pattern
for x in range(GRID):
    for y in range(GRID):
        if (x + y) % 2 == 0:
            Entity(model='cube',
                   position=(x - (GRID - 1) / 2, 0.01, y - (GRID - 1) / 2),
                   scale=(1, 0.02, 1),
                   color=color.rgb(70, 140, 70))

# walls
wall_color = color.rgb(120, 80, 50)
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.5,  GRID / 2 + 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)
Entity(model='cube', position=( GRID / 2 + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      origin=(0, 0), position=(0, 0), scale=3,
                      color=color.red, background=True, enabled=False)

# ---------------- Game state ----------------
snake = []
direction = (1, 0)
food = None
score = 0
game_over = False
timer = 0.0
segment_entities = []

head_material = color.rgb(0, 220, 0)
body_material = color.rgb(0, 170, 0)
food_entity = Entity(model='cube', scale=0.7, color=color.rgb(220, 30, 30), y=0.5)


def to_world(c):
    return Vec3(c[0] - (GRID - 1) / 2, 0.5, c[1] - (GRID - 1) / 2)


def spawn_food():
    global food
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game()
        return
    food = random.choice(free)
    food_entity.position = to_world(food)
    food_entity.enabled = True


def make_segment_entity(index):
    e = Entity(model='cube', scale=0.9, color=body_material)
    segment_entities.append(e)
    return e


def new_game():
    global snake, direction, score, game_over, timer, segment_entities
    for e in segment_entities:
        destroy(e)
    segment_entities = []

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    score = 0
    game_over = False
    timer = 0.0

    score_text.text = 'Score: 0'
    game_over_text.enabled = False

    for i in range(len(snake)):
        e = make_segment_entity(i)
        e.color = head_material if i == 0 else body_material
        e.position = to_world(snake[i])

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True


def step():
    global snake, direction, score

    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game()
        return

    # self collision
    if (nx, ny) in snake:
        end_game()
        return

    snake.insert(0, (nx, ny))

    if (nx, ny) == food:
        score += 1
        score_text.text = f'Score: {score}'
        e = make_segment_entity(len(snake) - 1)
        e.position = to_world(snake[-1])
        spawn_food()
    else:
        snake.pop()

    # reposition segments, color head
    for i, e in enumerate(segment_entities):
        e.position = to_world(snake[i])
        e.color = head_material if i == 0 else body_material


def update():
    global direction, timer

    # steering
    nd = None
    if held_keys['w'] or held_keys['arrow up']:
        nd = (0, -1)
    elif held_keys['s'] or held_keys['arrow down']:
        nd = (0, 1)
    elif held_keys['a'] or held_keys['arrow left']:
        nd = (-1, 0)
    elif held_keys['d'] or held_keys['arrow right']:
        nd = (1, 0)

    if nd and (nd[0] != -direction[0] or nd[1] != -direction[1]):
        direction = nd

    # animate food
    if not game_over and food is not None:
        food_entity.rotation_y += time.dt * 120
        food_entity.y = 0.5 + abs(sin(time.time() * 4)) * 0.15

    if game_over:
        return

    # speed increases gradually with score
    interval = max(0.06, 0.22 - score * 0.006)
    timer += time.dt
    if timer >= interval:
        timer = 0.0
        step()


def input(key):
    if key == 'r':
        new_game()
    if key == 'escape':
        application.quit()


new_game()
app.run()
