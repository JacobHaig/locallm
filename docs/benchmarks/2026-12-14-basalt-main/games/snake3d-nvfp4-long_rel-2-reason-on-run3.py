from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 20, 16)
camera.rotation = (52, 0, 0)

board = Entity(model='cube', scale=(GRID, 1, GRID), y=-0.5, color=rgb(40, 90, 40))
for w in [((-GRID / 2 - 0.25, 0, 0), (0.5, 1, GRID + 1)),
          ((GRID / 2 + 0.25, 0, 0), (0.5, 1, GRID + 1)),
          ((0, 0, -GRID / 2 - 0.25), (GRID + 1, 1, 0.5)),
          ((0, 0, GRID / 2 + 0.25), (GRID + 1, 1, 0.5))]:
    Entity(model='cube', position=w[0], scale=w[1], color=rgb(90, 60, 40))

hud = Text(text='', position=(-0.65, 0.42), parent=camera, scale=0.6, color=color.white)
msg = Text(text='', position=(-0.35, 0.0), parent=camera, scale=0.9, color=color.red)

snake = []
snake_entities = []
food = None
direction = Vec3(1, 0, 0)
pending_dir = direction
score = 0
alive = True
move_timer = 0.0


def cell_pos(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if free:
        c = random.choice(free)
        if food is None:
            food = Entity(model='cube', scale=0.8, color=color.red)
        food.position = cell_pos(c)
        food.cell = c
    else:
        game_over('YOU WIN! Press R to restart')


def game_over(text):
    global alive
    alive = False
    msg.text = text


def reset():
    global snake, direction, pending_dir, score, alive, move_timer
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = Vec3(1, 0, 0)
    pending_dir = direction
    score = 0
    alive = True
    move_timer = 0.0
    msg.text = ''
    for i, c in enumerate(snake):
        e = Entity(model='cube', scale=0.9, position=cell_pos(c),
                   color=color.lime if i == 0 else color.green)
        snake_entities.append(e)
    spawn_food()


def current_interval():
    return max(0.07, 0.25 - score * 0.006)


def step():
    global snake, direction, pending_dir, score
    direction = pending_dir
    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID) or new_head in snake:
        game_over('GAME OVER - Press R to restart')
        return

    growing = (food is not None and new_head == food.cell)
    body_to_check = snake if growing else snake[:-1]
    if new_head in body_to_check:
        game_over('GAME OVER - Press R to restart')
        return

    snake.insert(0, new_head)
    e = Entity(model='cube', scale=0.9, position=cell_pos(new_head), color=color.lime)
    snake_entities[0].color = color.green
    snake_entities.insert(0, e)

    if growing:
        score += 1
        spawn_food()
    else:
        snake.pop()
        old = snake_entities.pop()
        destroy(old)

    hud.text = f'Score: {score}'


def update():
    global direction, pending_dir, move_timer

    if held_keys['r']:
        reset()
        return
    if not alive:
        return

    if held_keys['up arrow'] or held_keys['w']:
        pending_dir = Vec3(0, 0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        pending_dir = Vec3(0, 0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        pending_dir = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        pending_dir = Vec3(1, 0, 0)

    if pending_dir + direction != Vec3(0, 0, 0):
        pending_dir = direction

    move_timer += time.dt
    if move_timer >= current_interval():
        move_timer = 0.0
        step()

    if food is not None:
        food.rotation_y += time.dt * 90

reset()
app.run()
