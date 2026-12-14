from ursina import *
import random

GRID = 20
START = (GRID // 2, GRID // 2)

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (GRID / 2, GRID * 1.15, GRID * 0.95)
camera.look_at(Vec3(GRID / 2, 0, GRID / 2))
camera.fov = 55

# Board
ground = Entity(model='cube', color=color.rgb(25, 60, 30),
                position=(GRID / 2, -0.5, GRID / 2), scale=(GRID, 1, GRID))
for i in range(GRID + 1):
    Entity(model='cube', color=color.rgb(15, 40, 20),
           position=(i, 0.02, GRID / 2), scale=(0.04, 0.02, GRID))
    Entity(model='cube', color=color.rgb(15, 40, 20),
           position=(GRID / 2, 0.02, i), scale=(GRID, 0.02, 0.04))

# Walls
wall_color = color.rgb(70, 70, 90)
Entity(model='cube', color=wall_color, position=(GRID / 2, 0.5, -0.5), scale=(GRID + 2, 1, 1))
Entity(model='cube', color=wall_color, position=(GRID / 2, 0.5, GRID + 0.5), scale=(GRID + 2, 1, 1))
Entity(model='cube', color=wall_color, position=(-0.5, 0.5, GRID / 2), scale=(1, 1, GRID + 2))
Entity(model='cube', color=wall_color, position=(GRID + 0.5, 0.5, GRID / 2), scale=(1, 1, GRID + 2))

# Food
food = Entity(model='cube', scale=0.75, color=color.yellow)

# UI
score_text = Text(text='', position=(-0.85, 0.42), scale=2, color=color.white)
hint_text = Text(text='WASD / Arrow keys to steer', position=(-0.85, -0.45),
                 scale=1.2, color=color.gray)
gameover_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), origin=(0, 0),
                     scale=3, color=color.red, enabled=False)

# State
snake_cells = []
snake_entities = []
direction = (1, 0)
pending = None
food_cell = None
score = 0
alive = True
timer = 0.0


def cell_pos(c):
    return Vec3(c[0] + 0.5, 0.5, c[1] + 0.5)


def random_free_cell():
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    return random.choice(free) if free else None


def spawn_food():
    global food_cell
    c = random_free_cell()
    if c is None:
        end_game()
        return
    food_cell = c
    food.position = cell_pos(c)


def sync_snake():
    while len(snake_entities) < len(snake_cells):
        snake_entities.append(Entity(model='cube', scale=(0.9, 0.9, 0.9)))
    while len(snake_entities) > len(snake_cells):
        destroy(snake_entities.pop())
    for i, (e, c) in enumerate(zip(snake_entities, snake_cells)):
        e.position = cell_pos(c)
        e.color = color.rgb(40, 210, 60) if i == 0 else color.rgb(90, 230, 90)


def update_score():
    score_text.text = 'Score: %d' % score


def current_speed():
    return max(0.07, 0.25 - score * 0.006)


def end_game():
    global alive
    alive = False
    gameover_text.enabled = True


def step():
    global direction, pending, score
    if pending is not None:
        if pending != (-direction[0], -direction[1]):
            direction = pending
        pending = None

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return
    if (nx, nz) in snake_cells[:-1]:
        end_game()
        return

    ate = ((nx, nz) == food_cell)
    snake_cells.insert(0, (nx, nz))
    if ate:
        score += 1
        update_score()
        spawn_food()
    else:
        snake_cells.pop()
    sync_snake()


def reset_game():
    global snake_cells, snake_entities, direction, pending
    global score, alive, timer, food_cell
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    x, z = START
    snake_cells = [(x, z), (x - 1, z), (x - 2, z)]
    direction = (1, 0)
    pending = None
    score = 0
    alive = True
    timer = 0.0
    gameover_text.enabled = False
    sync_snake()
    spawn_food()
    update_score()


def input(key):
    global alive
    if key == 'r' and not alive:
        reset_game()


def update():
    global direction, pending, timer
    if not alive:
        return

    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = (0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        d = (0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        d = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        d = (1, 0)
    if d is not None:
        pending = d

    food.rotation_y += time.dt * 90
    food.rotation_x += time.dt * 45

    timer += time.dt
    if timer >= current_speed():
        timer -= current_speed()
        step()


reset_game()
app.run()
