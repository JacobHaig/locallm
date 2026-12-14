from ursina import *
import random
import math

GRID = 20
BASE_INTERVAL = 0.25
MIN_INTERVAL = 0.07

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background_color = color.rgb(25, 25, 45)

Directions = {
    'up': Vec2(0, 1),
    'down': Vec2(0, -1),
    'left': Vec2(-1, 0),
    'right': Vec2(1, 0),
}


def to_world(cell):
    x, y = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)


# ---- Board ----
Entity(model='plane', scale=(GRID, 1, GRID), y=0,
       texture='grid', textureScale=(GRID / 2, GRID / 2),
       color=color.dark_gray)

# ---- Walls ----
wall_color = color.rgb(90, 90, 140)


def wall(x, z, sx, sz):
    Entity(model='cube', position=(x, 0.5, z), scale=(sx, 1, sz),
           color=wall_color, collider='box')


wall(0, -GRID / 2 - 0.5, GRID + 2, 1)
wall(0, GRID / 2 + 0.5, GRID + 2, 1)
wall(-GRID / 2 - 0.5, 0, 1, GRID + 2)
wall(GRID / 2 + 0.5, 0, 1, GRID + 2)

# ---- Camera ----
camera.position = (0, 24, -20)
camera.look_at(Vec3(0, 0, 0))

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.8, parent=camera.ui, color=color.white)
gameover_text = Text(text='', origin=(0, 0), scale=2.2,
                     parent=camera.ui, color=color.red, enabled=False)

# ---- Entities ----
food = Entity(model='cube', scale=0.8, color=color.red)

snake_cells = []
snake_entities = []
food_cell = None
direction = Directions['right']
pending = Directions['right']
score = 0
game_over = False


def sync_snake():
    while len(snake_entities) < len(snake_cells):
        snake_entities.append(Entity(model='cube', scale=0.9, color=color.green))
    while len(snake_entities) > len(snake_cells):
        destroy(snake_entities.pop())
    for i, (e, cell) in enumerate(zip(snake_entities, snake_cells)):
        e.position = to_world(cell)
        e.color = color.lime if i == 0 else color.green


def spawn_food():
    global food_cell
    occupied = set(snake_cells)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if free:
        food_cell = random.choice(free)
        food.position = to_world(food_cell)


def current_interval():
    return max(MIN_INTERVAL, BASE_INTERVAL - score * 0.01)


def end_game():
    global game_over
    game_over = True
    gameover_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    gameover_text.enabled = True


def step():
    global direction, pending, score, game_over
    if game_over:
        return

    direction = pending
    hx, hy = snake_cells[0]
    nx, ny = hx + int(direction.x), hy + int(direction.y)
    eating = (nx, ny) == food_cell

    body_to_check = snake_cells if eating else snake_cells[:-1]
    if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in body_to_check:
        end_game()
        return

    snake_cells.insert(0, (nx, ny))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake_cells.pop()

    sync_snake()
    invoke(step, delay=current_interval())


def reset():
    global snake_cells, direction, pending, score, game_over, food_cell
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()

    snake_cells = [(GRID // 2, GRID // 2),
                   (GRID // 2 - 1, GRID // 2),
                   (GRID // 2 - 2, GRID // 2)]
    direction = Directions['right']
    pending = Directions['right']
    score = 0
    game_over = False

    score_text.text = 'Score: 0'
    gameover_text.enabled = False

    spawn_food()
    sync_snake()
    invoke(step, delay=current_interval())


key_map = {
    'up arrow': 'up', 'w': 'up',
    'down arrow': 'down', 's': 'down',
    'left arrow': 'left', 'a': 'left',
    'right arrow': 'right', 'd': 'right',
}


def on_key_press(key, modifiers):
    if key == 'r':
        reset()
        return
    if game_over:
        return
    name = key_map.get(key)
    if name:
        new_dir = Directions[name]
        if new_dir != -direction:
            pending = new_dir


def update():
    food.rotation_y += time.dt * 120
    food.y = 0.6 + math.sin(time.time() * 4) * 0.15


reset()
app.run()
