from ursina import *
import random

GRID = 20


def grid_to_world(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)


def interval_for_score():
    return max(0.07, 0.28 - score * 0.01)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.color = color.rgb(25, 28, 40)

camera.position = (0, 18, -16)
camera.rotation = (42, 0, 0)

# ground
Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
       color=color.rgb(40, 80, 40), collider=None)

# grid lines
for i in range(GRID + 1):
    v = i - GRID / 2
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(v, 0.02, 0),
           color=color.rgb(80, 130, 80), collider=None)
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.02, v),
           color=color.rgb(80, 130, 80), collider=None)

score_text = Text('', position=(-0.85, 0.43), scale=1.3, color=color.white, parent=camera)
speed_text = Text('', position=(-0.85, 0.34), scale=1.0, color=color.gray, parent=camera)
message = Text('', origin=(0, 0), position=(0, 0.1), scale=2, color=color.orange, parent=camera)

snake_cells = []
snake_entities = []
food = None
food_pos = None

direction = (0, 1)
pending_dir = None
score = 0
game_over_flag = False
timer = 0.0


def spawn_food():
    global food, food_pos
    if food:
        destroy(food)
        food = None
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        food_pos = None
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=grid_to_world(*food_pos),
                  color=color.yellow, collider=None)


def make_segment(cell, is_head):
    return Entity(model='cube',
                  scale=0.95 if is_head else 0.9,
                  position=grid_to_world(*cell),
                  color=color.green,
                  collider=None)


def update_text():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {1.0 / interval_for_score():.1f} cells/s'


def reset():
    global snake_cells, snake_entities, direction, pending_dir, score
    global game_over_flag, timer, food_pos
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
    snake_cells = [(10, 10), (10, 9), (10, 8)]
    snake_entities = [make_segment(c, i == 0) for i, c in enumerate(snake_cells)]
    direction = (0, 1)
    pending_dir = None
    score = 0
    game_over_flag = False
    timer = 0.0
    spawn_food()
    message.text = ''
    update_text()


def step():
    global direction, pending_dir, score, game_over_flag, timer
    if pending_dir:
        direction = pending_dir
        pending_dir = None

    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake_cells:
        game_over_flag = True
        message.text = 'GAME OVER\nPress R to restart'
        return

    new_pos = (nx, nz)
    ate = (new_pos == food_pos)

    head = make_segment(new_pos, True)
    snake_entities.insert(0, head)
    snake_cells.insert(0, new_pos)

    if ate:
        score += 1
        spawn_food()
        if food_pos is None:
            game_over_flag = True
            message.text = 'YOU WIN!\nPress R to restart'
    else:
        destroy(snake_entities.pop())
        snake_cells.pop()

    for i, e in enumerate(snake_entities):
        e.color = color.rgb(90, 255, 90) if i == 0 else color.green

    update_text()


def update():
    global timer
    if game_over_flag:
        return
    timer += dt
    if timer >= interval_for_score():
        timer = 0.0
        step()
    if food:
        food.y = 0.5 + sin(time.time() * 5) * 0.12
        food.rotation_y += dt * 90


def input(key):
    global pending_dir
    mapping = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in mapping and not game_over_flag:
        d = mapping[key]
        last = pending_dir if pending_dir else direction
        if d[0] != -last[0] or d[1] != -last[1]:
            pending_dir = d
    if key == 'r':
        reset()


reset()
app.run()
