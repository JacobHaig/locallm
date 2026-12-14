from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

Camera.position = (0, 24, -19)
Camera.rotation = (58, 0, 0)

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=False)
AmbientLight(color=color.rgb(120, 120, 130))


def cell_pos(x, y):
    return Vec3(x - (GRID - 1) / 2, 0, y - (GRID - 1) / 2)


# ---- floor checkerboard ----
for x in range(GRID):
    for y in range(GRID):
        Entity('plane',
               position=cell_pos(x, y),
               scale=(1, 1, 1),
               color=color.rgb(70, 150, 70) if (x + y) % 2 == 0 else color.rgb(55, 125, 55),
               collider=None)

# ---- walls ----
wh = 1.2
for pos, scl in [
    ((0, wh / 2, -GRID / 2 - 0.25), (GRID + 1, wh, 0.5)),
    ((0, wh / 2, GRID / 2 + 0.25), (GRID + 1, wh, 0.5)),
    ((-GRID / 2 - 0.25, wh / 2, 0), (0.5, wh, GRID + 1)),
    ((GRID / 2 + 0.25, wh / 2, 0), (0.5, wh, GRID + 1)),
]:
    Entity('cube', position=pos, scale=scl, color=color.rgb(90, 90, 100), collider=None)

# ---- entities ----
snake_entities = []
food = Entity(model='cube', color=color.red, scale=(0.8, 0.8, 0.8))

score_text = Text(text='', position=(-0.87, 0.45), scale=1.6, color=color.white,
                  parent=Camera)
gameover_text = Text(text='', position=(0, 0), anchor='center', scale=2,
                     color=color.red, parent=Camera, enabled=False)

# ---- game state ----
snake = []
direction = Vec2(1, 0)
pending = None
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0.0

KEY_DIRS = {
    'w': Vec2(0, 1), 'up': Vec2(0, 1),
    's': Vec2(0, -1), 'down': Vec2(0, -1),
    'a': Vec2(-1, 0), 'left': Vec2(-1, 0),
    'd': Vec2(1, 0), 'right': Vec2(1, 0),
}


def spawn_food():
    global food_pos
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    food.position = cell_pos(*food_pos) + Vec3(0, 0.5, 0)


def refresh_snake_visuals():
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity('cube', scale=(0.9, 0.9, 0.9)))
    for i, e in enumerate(snake_entities):
        e.position = cell_pos(*snake[i]) + Vec3(0, 0.5, 0)
        e.color = color.rgb(200, 255, 80) if i == 0 else color.rgb(30, 160, 60)


def reset():
    global snake, direction, pending, score, game_over, move_timer
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = Vec2(1, 0)
    pending = None
    score = 0
    game_over = False
    move_timer = 0.0
    gameover_text.enabled = False
    refresh_snake_visuals()
    spawn_food()
    score_text.text = f'Score: {score}'


def end_game():
    global game_over
    game_over = True
    snake_entities[0].color = color.rgb(255, 60, 60)
    gameover_text.text = 'GAME OVER\nPress R to restart'
    gameover_text.enabled = True


def step():
    global direction, pending, score, move_timer
    if pending is not None:
        direction = pending
        pending = None

    hx, hy = snake[0]
    nx, ny = hx + int(direction.x), hy + int(direction.y)

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return
    # self collision (tail cell frees up unless we just ate)
    will_eat = (nx, ny) == food_pos
    body = snake if will_eat else snake[:-1]
    if (nx, ny) in body:
        end_game()
        return

    snake.insert(0, (nx, ny))
    if will_eat:
        score += 1
        score_text.text = f'Score: {score}'
        refresh_snake_visuals()
        spawn_food()
    else:
        snake.pop()
        refresh_snake_visuals()


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    interval = max(0.06, 0.2 - score * 0.004)
    if move_timer >= interval:
        move_timer = 0.0
        step()
    if not game_over:
        food.rotation_y += time.dt * 120


def on_key_press(key, modifiers):
    global pending, direction
    if key == 'r':
        if game_over:
            reset()
        return
    if key in KEY_DIRS and not game_over:
        d = KEY_DIRS[key]
        base = pending if pending is not None else direction
        if d.x != -base.x or d.y != -base.y:
            pending = d


reset()
app.run()
