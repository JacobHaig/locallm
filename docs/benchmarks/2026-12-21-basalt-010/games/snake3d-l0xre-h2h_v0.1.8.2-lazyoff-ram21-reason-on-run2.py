import random
from ursina import *

GRID = 20


def to_world(gx, gy):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 30)

camera.position = (0, 24, 20)
camera.rotation = Vec3(55, 0, 0)

# board floor
Entity(model='plane', scale=(GRID, 1, GRID), color=color.gray(0.3), y=0)
# checker pattern for readability
for x in range(GRID):
    for y in range(GRID):
        if (x + y) % 2 == 0:
            Entity(model='plane', scale=(0.98, 1, 0.98),
                   position=to_world(x, y) + Vec3(0, -0.48, 0),
                   color=color.gray(0.25))

# border walls
wall_color = color.rgb(70, 110, 200)
for pos, sc in [
    ((0, 0.5, GRID / 2 + 0.5), (GRID + 2, 1, 1)),
    ((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1)),
    ((GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID + 2)),
    ((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID + 2)),
]:
    Entity(model='cube', position=pos, scale=sc, color=wall_color)

score_text = Text('', position=(-0.85, 0.45), scale=2, color=color.gold)
msg_text = Text('', position=(0, 0), scale=2.5, origin=(0, 0), color=color.white)

snake_parts = []
food = None
food_cell = None
body = []
direction = (0, -1)
pending_dir = None
score = 0
speed = 0.18
alive = False
step_timer = 0.0


def add_segment(gx, gy, shade=0.5):
    e = Entity(model='cube', scale=0.9, position=to_world(gx, gy),
               color=color.rgb(30, int(255 * shade), 60))
    snake_parts.append(e)
    return e


def spawn_food():
    global food, food_cell
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in body]
    if not free:
        food_cell = None
        return False
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, position=to_world(*food_cell),
                      color=color.red)
    else:
        food.position = to_world(*food_cell)
    return True


def update_score():
    score_text.text = f'Score: {score}'


def reset():
    global body, direction, pending_dir, score, speed, alive, step_timer
    global food, food_cell
    for e in snake_parts:
        destroy(e)
    snake_parts.clear()
    if food is not None:
        destroy(food)
        food = None
    food_cell = None
    body = [(GRID // 2, GRID // 2),
            (GRID // 2, GRID // 2 + 1),
            (GRID // 2, GRID // 2 + 2)]
    direction = (0, -1)
    pending_dir = None
    score = 0
    speed = 0.18
    alive = True
    step_timer = 0.0
    for i, (gx, gy) in enumerate(body):
        add_segment(gx, gy, shade=max(0.25, 1.0 - i * 0.08))
    spawn_food()
    update_score()
    msg_text.text = ''


def game_over(reason):
    global alive
    alive = False
    msg_text.text = f'Game over: {reason}\nPress R to restart'
    if snake_parts:
        snake_parts[0].color = color.red


def step():
    global body, direction, pending_dir, score, speed
    if alive:
        if pending_dir is not None:
            if pending_dir != (-direction[0], -direction[1]):
                direction = pending_dir
        pending_dir = None

        hx, hy = body[0]
        nx, ny = hx + direction[0], hy + direction[1]

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            game_over('hit the wall')
            return

        growing = (food_cell is not None and (nx, ny) == food_cell)
        occupied = body if growing else body[:-1]
        if (nx, ny) in occupied:
            game_over('hit yourself')
            return

        body.insert(0, (nx, ny))
        if growing:
            score += 1
            speed = max(0.06, speed - 0.004)
            update_score()
            add_segment(*body[-1], shade=max(0.25, 1.0 - len(body) * 0.02))
            if not spawn_food():
                game_over('you filled the board!')
                return
        else:
            body.pop()

        for i, (gx, gy) in enumerate(body):
            if i < len(snake_parts):
                snake_parts[i].position = to_world(gx, gy)
                shade = max(0.25, 1.0 - i * 0.03)
                snake_parts[i].color = color.rgb(30, int(255 * shade), 60)

        if food is not None:
            food.rotation.y += time.dt * 180
            food.y = 0.5 + sin(time.time() * 5) * 0.15


def update():
    global direction, pending_dir, step_timer

    if held_keys['escape']:
        application.quit()
    if held_keys['r']:
        reset()
        return

    if not alive:
        return

    if held_keys['up arrow'] or held_keys['w']:
        pending_dir = (0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        pending_dir = (0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        pending_dir = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        pending_dir = (1, 0)

    step_timer += time.dt
    if step_timer >= speed:
        step_timer = 0.0
        step()


reset()
app.run()
