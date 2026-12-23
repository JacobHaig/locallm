from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

EditorCamera().enabled = False
camera.position = (0, 26, -18)
camera.rotation = (52, 0, 0)

board = Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
               color=color.hex('#3a7d44'))

wall_color = color.hex('#8a7a5f')
Entity(model='cube', position=(-GRID / 2 - 0.25, 0.4, 0), scale=(0.5, 0.8, GRID + 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.25, 0.4, 0), scale=(0.5, 0.8, GRID + 1), color=wall_color)
Entity(model='cube', position=(0, 0.4, -GRID / 2 - 0.25), scale=(GRID + 1, 0.8, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.4, GRID / 2 + 0.25), scale=(GRID + 1, 0.8, 0.5), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
over_text = Text(text='GAME OVER\n\nPress R to restart', position=(0, 0), origin=(0, 0),
                 scale=3, color=color.red)
over_text.enabled = False


def cell_pos(x, z):
    return Vec3(x - (GRID - 1) / 2, 0.5, z - (GRID - 1) / 2)


snake_cells = []
snake_entities = []
food = None
food_cell = None
direction = (0, 1)
alive = True
score = 0
step_interval = 0.22
step_timer = 0.0


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    if not free:
        game_over()
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                      position=cell_pos(*food_cell), color=color.red)
    else:
        food.position = cell_pos(*food_cell)


def game_over():
    global alive
    alive = False
    over_text.enabled = True


def reset():
    global snake_cells, snake_entities, direction, alive, score, step_interval, step_timer, food
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    start = GRID // 2
    snake_cells = [(start, start - i) for i in range(3)]
    for i, (x, z) in enumerate(snake_cells):
        snake_entities.append(Entity(model='cube', scale=0.9, position=cell_pos(x, z),
                                     color=color.lime if i == 0 else color.green.dark))
    direction = (0, 1)
    alive = True
    score = 0
    step_interval = 0.22
    step_timer = 0.0
    score_text.text = 'Score: 0'
    over_text.enabled = False
    if food is not None:
        destroy(food)
        food = None
    spawn_food()


def do_step():
    global direction, score, step_interval
    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        d = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        d = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        d = (1, 0)
    if d is not None and d != (-direction[0], -direction[1]):
        direction = d

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake_cells:
        game_over()
        return

    snake_cells.insert(0, (nx, nz))

    if (nx, nz) == food_cell:
        score += 1
        score_text.text = f'Score: {score}'
        step_interval = max(0.07, 0.22 - score * 0.006)
        tx, tz = snake_cells[-1]
        snake_entities.append(Entity(model='cube', scale=0.9,
                                     position=cell_pos(tx, tz), color=color.green.dark))
        spawn_food()
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())

    for e, (x, z) in zip(snake_entities, snake_cells):
        e.position = cell_pos(x, z)


def update():
    global step_timer
    if alive:
        step_timer += time.dt
        if step_timer >= step_interval:
            step_timer = 0.0
            do_step()


def input(key):
    if key == 'r':
        reset()


reset()
app.run()
