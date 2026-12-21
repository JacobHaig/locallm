from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, 20)
camera.rotation = (50, 0, 0)

DirectionalLight(y=20, shadows=False)

# ---- Board ----
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(25, 60, 25), y=0)
line_col = color.rgba(1, 1, 1, 0.12)
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.04, 0.02, GRID), color=line_col, position=(p, 0.02, 0), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), color=line_col, position=(0, 0.02, p), unlit=True)

t = 0.5
wall_col = color.rgb(90, 90, 90)
Entity(model='cube', scale=(GRID + 2 * t, 1, t), color=wall_col, position=(0, 0, -(GRID / 2 + t / 2)))
Entity(model='cube', scale=(GRID + 2 * t, 1, t), color=wall_col, position=(0, 0, GRID / 2 + t / 2))
Entity(model='cube', scale=(t, 1, GRID), color=wall_col, position=(-(GRID / 2 + t / 2), 0, 0))
Entity(model='cube', scale=(t, 1, GRID), color=wall_col, position=(GRID / 2 + t / 2, 0, 0))

# ---- HUD ----
score_text = Text(text='Score: 0', position=(-0.85, 0.44), scale=1.8, color=color.white)
hint_text = Text(text='WASD / Arrows to steer  |  R to restart',
                 position=(-0.85, -0.46), scale=1.1, color=color.rgba(255, 255, 255, 180))
gameover_text = Text(text='', position=(0, 0), scale=2.5, color=color.red, origin=(0, 0), enabled=False)

# ---- Game state ----
snake = []
segments = []
direction = (0, -1)
pending = (0, -1)
food_pos = None
food = None
score = 0
step_timer = 0.0
game_over = False


def to_world(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0, cell[1] - GRID / 2 + 0.5)


def spawn_food():
    global food_pos, food
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game('You Win!  Press R to restart')
        return
    food_pos = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.red, position=to_world(food_pos))
    else:
        food.position = to_world(food_pos)
        food.enabled = True


def end_game(msg='Game Over!  Press R to restart'):
    global game_over
    game_over = True
    gameover_text.text = msg
    gameover_text.enabled = True


def restart():
    global snake, segments, direction, pending, score, step_timer, game_over
    for s in segments:
        destroy(s)
    segments = []
    cx, cy = GRID // 2, GRID // 2
    snake = [(cx, cy), (cx, cy + 1), (cx, cy + 2)]
    direction = (0, -1)
    pending = (0, -1)
    score = 0
    step_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    gameover_text.enabled = False
    n = len(snake)
    for i, cell in enumerate(snake):
        col = color.lerp(color.green, color.dark_green, i / max(1, n - 1))
        segments.append(Entity(model='cube', scale=(0.9, 0.9, 0.9), color=col, position=to_world(cell)))
    spawn_food()


def set_pending(dx, dy):
    global pending
    if (dx, dy) != (-direction[0], -direction[1]):
        pending = (dx, dy)


def step():
    global snake, segments, direction, pending, score
    direction = pending
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    if not (0 <= nx < GRID and 0 <= ny < GRID):
        end_game()
        return

    grew = ((nx, ny) == food_pos)
    collision_body = snake if grew else snake[:-1]
    if (nx, ny) in set(collision_body):
        end_game()
        return

    snake.insert(0, (nx, ny))
    if grew:
        score += 1
        score_text.text = f'Score: {score}'
        segments.insert(0, Entity(model='cube', scale=(0.9, 0.9, 0.9)))
        spawn_food()
    else:
        destroy(segments.pop())

    for i, ent in enumerate(segments):
        ent.position = to_world(snake[i])
        ent.color = color.lerp(color.green, color.dark_green, i / max(1, len(snake) - 1))


def input(key):
    if key == 'r':
        restart()


def update():
    if not game_over:
        if held_keys['up arrow'] or held_keys['w']:
            set_pending(0, -1)
        if held_keys['down arrow'] or held_keys['s']:
            set_pending(0, 1)
        if held_keys['left arrow'] or held_keys['a']:
            set_pending(-1, 0)
        if held_keys['right arrow'] or held_keys['d']:
            set_pending(1, 0)

        step_timer += time.dt
        delay = max(0.06, 0.20 - score * 0.005)
        if step_timer >= delay:
            step_timer = 0.0
            step()

    if food is not None and not game_over:
        food.rotation_y += time.dt * 120
        food.y = 0.35 + abs(sin(time.time() * 4.0)) * 0.25


restart()
app.run()
