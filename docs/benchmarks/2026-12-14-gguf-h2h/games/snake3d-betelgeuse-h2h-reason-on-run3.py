from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 18, 28)
scene.background.color = color.rgb(18, 18, 28)

# Camera looking down at an angle
camera.position = (0, 24, 17)
camera.rotation = (55, 0, 0)

# Ground with grid look
Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       texture_scale=(GRID, GRID), color=color.rgb(35, 90, 50))

# Border walls
def wall(x, z, sx, sz):
    Entity(model='cube', scale=(sx, 1, sz), color=color.gray(0.35),
           position=(x, 0.5, z), collider='box')

wall(0,  GRID / 2 + 0.25, GRID + 1, 0.5)
wall(0, -GRID / 2 - 0.25, GRID + 1, 0.5)
wall( GRID / 2 + 0.25, 0, 0.5, GRID + 1)
wall(-GRID / 2 - 0.25, 0, 0.5, GRID + 1)

# UI
score_text = Text('', position=(-0.87, 0.45), scale=2, color=color.white)
msg_text = Text('', origin=(0, 0), scale=2.6, color=color.orange)


def wp(cell):
    """Grid cell -> world position."""
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


snake = []
snake_entities = []
food = None
food_entity = None
direction = (1, 0)
pending = []
score = 0
game_over = False
acc = 0.0


def spawn_food():
    global food, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        return
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.7, color=color.red)
    food_entity.position = wp(food)


def reset():
    global snake, snake_entities, food, direction, pending
    global score, game_over, acc
    for e in snake_entities:
        destroy(e)
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    direction = (1, 0)
    pending = []
    score = 0
    game_over = False
    acc = 0.0
    snake_entities = []
    for i, c in enumerate(snake):
        col = color.green if i == 0 else color.lime
        snake_entities.append(Entity(model='cube', scale=0.9,
                                     color=col, position=wp(c)))
    spawn_food()
    msg_text.text = ''
    score_text.text = 'Score: 0'


def steer(d):
    if game_over:
        return
    last = pending[-1] if pending else direction
    if d[0] == -last[0] and d[1] == -last[1]:
        return  # no 180-degree turns
    if len(pending) < 2:
        pending.append(d)


def step():
    global direction, score, game_over
    if pending:
        direction = pending.pop(0)

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    growing = ((nx, nz) == food)
    body = snake if growing else snake[:-1]

    # Wall or self collision
    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
        game_over = True
        msg_text.text = 'GAME OVER\nPress R to restart'
        return

    # Move head
    snake.insert(0, (nx, nz))
    snake_entities.insert(0, Entity(model='cube', scale=0.95,
                                    color=color.green, position=wp((nx, nz))))

    if growing:
        score += 1
        spawn_food()
    else:
        snake.pop()
        destroy(snake_entities.pop())

    # Re-sync visuals (slight taper towards the tail)
    for i, e in enumerate(snake_entities):
        e.position = wp(snake[i])
        e.scale = 0.95 - min(0.35, i * 0.012)

    score_text.text = 'Score: ' + str(score)


def input(key):
    if game_over:
        if key == 'r':
            reset()
        return
    if key in ('up arrow', 'w'):
        steer((0, -1))
    elif key in ('down arrow', 's'):
        steer((0, 1))
    elif key in ('left arrow', 'a'):
        steer((-1, 0))
    elif key in ('right arrow', 'd'):
        steer((1, 0))


def update():
    global acc
    if game_over:
        return

    step_time = max(0.07, 0.20 - score * 0.005)  # speed increases gradually
    acc += time.dt
    if acc >= step_time:
        acc = 0.0
        step()

    if food_entity is not None:
        food_entity.rotation_y += time.dt * 120
        food_entity.y = 0.5 + math.sin(time.time() * 4) * 0.15


reset()
app.run()
