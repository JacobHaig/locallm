from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.borderless = False

# --- scene ---
Entity(model='cube', scale=(GRID + 2, 0.2, GRID + 2), position=(GRID / 2, -0.1, GRID / 2),
       color=color.rgb(35, 80, 35), collider='box')

wall_color = color.rgb(90, 90, 115)
for scale, pos in [
    ((GRID + 1.2, 0.8, 0.6), (GRID / 2, 0.3, -0.8)),
    ((GRID + 1.2, 0.8, 0.6), (GRID / 2, 0.3, GRID + 0.8)),
    ((0.6, 0.8, GRID + 1.2), (-0.8, 0.3, GRID / 2)),
    ((0.6, 0.8, GRID + 1.2), (GRID + 0.8, 0.3, GRID / 2)),
]:
    Entity(model='cube', scale=scale, position=pos, color=wall_color, collider='box')

camera.position = (GRID / 2, 24, GRID + 9)
camera.fov = 70
camera.look_at(Vec3(GRID / 2, 0, GRID / 2))
Entity(directional_light=True, rotation=(55, -40, 0))

score_text = Text('', position=(-0.87, 0.45), scale=2, color=color.white)
msg_text = Text('', position=(0, 0.05), anchor='center', scale=2.2, color=color.orange)

food = Entity(model='cube', scale=0.85, color=color.rgb(255, 60, 60))
food.grid = (0, 0)

# --- game state ---
snake = []
snake_entities = []
direction = (1, 0)
pending_dir = (1, 0)
score = 0
alive = True
step_timer = 0.0


def opposite(a, b):
    return (a[0] == -b[0] and a[1] == -b[1])


def cell_pos(x, z):
    return Vec3(x + 0.5, 0.5, z + 0.5)


def make_segment(grid_pos, is_head=False):
    return Entity(model='cube', scale=0.92,
                  color=color.rgb(255, 170, 40) if is_head else color.rgb(60, 210, 110),
                  position=cell_pos(*grid_pos), collider='box')


def spawn_food():
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        game_over()
        return
    fp = random.choice(free)
    food.grid = fp
    food.position = cell_pos(*fp)


def game_over():
    global alive
    alive = False
    snake_entities[0].color = color.red
    msg_text.text = 'GAME OVER\nScore: {}\n\nPress R to restart'.format(score)


def reset_game():
    global snake, snake_entities, direction, pending_dir, score, alive, step_timer
    for e in snake_entities:
        destroy(e)
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    alive = True
    step_timer = 0.0
    snake_entities = [make_segment(snake[0], True)]
    for s in snake[1:]:
        snake_entities.append(make_segment(s))
    for i, seg in enumerate(snake):
        snake_entities[i].position = cell_pos(*seg)
    spawn_food()
    msg_text.text = ''
    score_text.text = 'Score: {}'.format(score)


def step():
    global direction, pending_dir, score, alive
    if not opposite(pending_dir, direction):
        direction = pending_dir

    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        game_over()
        return

    eating = (nx, nz) == food.grid
    body = snake if eating else snake[:-1]
    if (nx, nz) in body:
        game_over()
        return

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        snake_entities.append(make_segment((nx, nz), is_head=True))
    else:
        destroy(snake_entities.pop())

    for i, seg in enumerate(snake):
        snake_entities[i].position = cell_pos(*seg)

    if eating:
        spawn_food()


def step_interval():
    return max(0.09, 0.25 - score * 0.006)


def input(key):
    if not alive:
        return
    cand = None
    if held_keys['up arrow'] or held_keys['w']:
        cand = (0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        cand = (0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        cand = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        cand = (1, 0)
    if cand and not opposite(cand, direction):
        global pending_dir
        pending_dir = cand


def update():
    global step_timer
    food.rotation_y += 120 * time.dt

    if not alive:
        if held_keys['r']:
            reset_game()
        return

    step_timer += time.dt
    while step_timer >= step_interval() and alive:
        step_timer -= step_interval()
        step()


reset_game()
app.run()
