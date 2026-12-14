from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 45)

# ---------- world ----------
floor = Entity(model='cube', color=color.rgb(45, 95, 45),
               scale=(GRID, 0.5, GRID), y=-0.25)

wall_h = 1.0
for pos, scl in [
    ((0, wall_h / 2, -GRID / 2 - 0.25), (GRID + 1, wall_h, 0.5)),
    ((0, wall_h / 2,  GRID / 2 + 0.25), (GRID + 1, wall_h, 0.5)),
    ((-GRID / 2 - 0.25, wall_h / 2, 0), (0.5, wall_h, GRID + 1)),
    (( GRID / 2 + 0.25, wall_h / 2, 0), (0.5, wall_h, GRID + 1)),
]:
    Entity(model='cube', position=pos, scale=scl, color=color.rgb(130, 130, 150))

camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))

# ---------- ui ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      origin=(0, 0), position=(0, 0), scale=2.5, color=color.red)
game_over_text.enabled = False

# ---------- game state ----------
snake = []
segments = []
food = None
direction = (1, 0)
next_dir = (1, 0)
alive = True
score = 0
step_timer = 0.0


def grid_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def step_interval():
    return max(0.07, 0.22 - score * 0.004)


def spawn_food():
    global food
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    cell = random.choice(free)
    if food is not None:
        destroy(food)
    food = Entity(model='cube', scale=0.8, color=color.red, position=grid_pos(*cell))
    food.cell = cell


def build_snake():
    global snake, segments, direction, next_dir, step_timer
    for e in segments:
        destroy(e)
    segments = []
    snake = [(10, 10), (9, 10), (8, 10)]
    for i, (x, z) in enumerate(snake):
        col = color.rgb(255, 220, 0) if i == 0 else color.rgb(50, 200, 80)
        segments.append(Entity(model='cube', scale=0.9, color=col,
                               position=grid_pos(x, z)))
    direction = (1, 0)
    next_dir = (1, 0)
    step_timer = 0.0


def restart():
    global alive, score
    alive = True
    score = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    build_snake()
    spawn_food()


def end_game():
    global alive
    alive = False
    game_over_text.enabled = True


def handle_input():
    global next_dir
    if held_keys['up arrow'] or held_keys['w']:
        want = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        want = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        want = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        want = (1, 0)
    else:
        return
    if want[0] == -direction[0] and want[1] == -direction[1]:
        return
    next_dir = want


def step():
    global direction, next_dir, score
    direction = next_dir
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return

    eating = (nx, nz) == food.cell
    body = snake if eating else snake[:-1]
    if (nx, nz) in body:
        end_game()
        return

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()

    if len(segments) < len(snake):
        segments.append(Entity(model='cube', scale=0.9,
                               color=color.rgb(50, 200, 80),
                               position=grid_pos(*snake[-1])))
    segments[0].color = color.rgb(255, 220, 0)
    for i, (x, z) in enumerate(snake):
        segments[i].position = grid_pos(x, z)


def update():
    if not alive:
        if held_keys['r']:
            restart()
        return
    handle_input()
    if food is not None:
        food.rotation_y += time.dt * 90
        food.scale = 0.75 + 0.1 * sin(time.time() * 6)
    step_timer += time.dt
    if step_timer >= step_interval():
        step_timer = 0.0
        step()


build_snake()
spawn_food()
app.run()
