from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2.0
START_INTERVAL = 0.18
MIN_INTERVAL = 0.06


def cell_pos(gx, gy):
    return (gx - HALF, gy - HALF, 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 35)

camera.position = (0, -17, 17)
camera.rotation = (45, 0, 0)
camera.fov = 60

# Board floor
Entity(model='cube', scale=(GRID + 2, GRID + 2, 0.2),
       position=(0, 0, -0.1), color=color.rgb(45, 110, 55))

# Walls around the board
wall_color = color.rgb(90, 90, 115)
for p, s in [((0, GRID / 2 + 0.5, 0.5), (GRID + 2, 1, 1.5)),
             ((0, -GRID / 2 - 0.5, 0.5), (GRID + 2, 1, 1.5)),
             ((GRID / 2 + 0.5, 0, 0.5), (1, GRID, 1.5)),
             ((-GRID / 2 - 0.5, 0, 0.5), (1, GRID, 1.5))]:
    Entity(model='cube', position=p, scale=s, color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                 position=(-0.85, -0.45), origin=(-0.5, -0.5),
                 scale=1.1, color=color.rgba(255, 255, 255, 180))
msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                color=color.yellow, enabled=False)

# Game state
snake_cells = []
body_entities = []
food = None
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0


def spawn_food():
    global food, food_entity
    occupied = set(snake_cells)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if not free:  # board full, player basically won
        end_game()
        return
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                             color=color.red)
    food_entity.position = cell_pos(*food)


def refresh_visuals():
    while len(body_entities) < len(snake_cells):
        body_entities.append(Entity(model='cube', scale=(0.9, 0.9, 0.9),
                                    color=color.green))
    while len(body_entities) > len(snake_cells):
        destroy(body_entities.pop())
    for i, (e, cell) in enumerate(zip(body_entities, snake_cells)):
        e.position = cell_pos(*cell)
        e.color = color.lime if i == 0 else color.green


def end_game():
    global game_over
    game_over = True
    msg_text.text = 'GAME OVER\nScore: {}\nPress R to restart'.format(score)
    msg_text.enabled = True


def reset():
    global snake_cells, direction, next_direction, score
    global game_over, move_timer
    for e in body_entities:
        destroy(e)
    body_entities.clear()
    snake_cells = [(8, 10), (7, 10), (6, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    score_text.text = 'Score: 0'
    msg_text.enabled = False
    spawn_food()
    refresh_visuals()


def step():
    global direction, score, move_timer
    direction = next_direction
    hx, hy = snake_cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game()
        return

    eating = (nx, ny) == food
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if (nx, ny) in body_to_check:
        end_game()
        return

    snake_cells.insert(0, (nx, ny))
    if eating:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        spawn_food()
    else:
        snake_cells.pop()
    refresh_visuals()


def update():
    global move_timer
    if game_over:
        return

    # steering
    nd = None
    if held_keys['up arrow'] or held_keys['w']:
        nd = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        nd = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        nd = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        nd = (1, 0)
    if nd and not (nd[0] == -direction[0] and nd[1] == -direction[1]):
        next_direction = nd

    # food animation
    if food_entity:
        t = time.time() * 4
        food_entity.rotation_y = t * 40
        s = 0.7 + 0.15 * (1 + __import__('math').sin(t))
        food_entity.scale = (s, s, s)

    # timed stepping (speed increases with score)
    move_timer += time.dt
    interval = max(MIN_INTERVAL, START_INTERVAL - score * 0.004)
    if move_timer >= interval:
        move_timer = 0.0
        step()


def input(key):
    if key == 'r':
        reset()


reset()
app.run()
