from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 17, -14)
camera.rotation = (50, 0, 0)
camera.fov = 70

# --- board ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, position=(0, 0, 0))
wall_color = color.gray
wall_h = 1.0
walls = [
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2, -GRID / 2 - 0.25), color=wall_color),
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2,  GRID / 2 + 0.25), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-GRID / 2 - 0.25, wall_h / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=( GRID / 2 + 0.25, wall_h / 2, 0), color=wall_color),
]

# --- food ---
food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red)
food_pos = None

# --- HUD ---
score_text = Text('', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text('', position=(0, 0), scale=2.2, color=color.red, anchor_center=True)
game_over_text.enabled = False

# --- game state ---
snake = []          # list of (x, y) grid coords, head first
entities = []       # cube entities matching snake segments
direction = Vec2(1, 0)
pending = None
alive = True
score = 0
timer = 0.0


def cell_to_world(cx, cy):
    return Vec3((cx - GRID // 2 + 0.5) * CELL, 0.5, (cy - GRID // 2 + 0.5) * CELL)


def speed_interval():
    return max(0.07, 0.22 - score * 0.008)


def make_segment_entity(cx, cy, head=False):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               position=cell_to_world(cx, cy),
               color=color.light_green if head else color.green)
    return e


def spawn_food():
    global food_pos
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game('You win!  Press R to restart')
        return
    food_pos = random.choice(free)
    food.position = cell_to_world(*food_pos)
    food.enabled = True


def update_score():
    score_text.text = f'Score: {score}'


def end_game(message):
    global alive
    alive = False
    food.enabled = False
    game_over_text.text = message + '\nPress R to restart'
    game_over_text.enabled = True


def reset():
    global snake, entities, direction, pending, alive, score, timer
    for e in entities:
        destroy(e)
    entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = Vec2(1, 0)
    pending = None
    alive = True
    score = 0
    timer = 0.0
    game_over_text.enabled = False
    for i, (cx, cy) in enumerate(snake):
        entities.append(make_segment_entity(cx, cy, head=(i == 0)))
    update_score()
    spawn_food()


def try_set_direction(d):
    global pending
    base = pending if pending is not None else direction
    if d == -base:
        return
    pending = d


def step():
    global direction, pending, alive, score
    if pending is not None:
        direction = pending
        pending = None

    hx, hy = snake[0]
    head = (hx + int(direction.x), hy + int(direction.y))

    if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID or head in snake:
        end_game('Game over!')
        return

    eaten = (head == food_pos)
    snake.insert(0, head)

    if eaten:
        score += 1
        update_score()
        entities.append(make_segment_entity(*snake[-1]))
        spawn_food()
    else:
        tail = snake.pop()
        destroy(entities.pop())

    # repaint head color, reposition all segments
    for i, e in enumerate(entities):
        e.position = cell_to_world(*snake[i])
        e.color = color.light_green if i == 0 else color.green

    if not entities:  # safety (shouldn't happen)
        end_game('Game over!')


def input(key):
    if not alive:
        if key == 'r':
            reset()
        return
    if key in ('up arrow', 'w'):
        try_set_direction(Vec2(0, 1))
    elif key in ('down arrow', 's'):
        try_set_direction(Vec2(0, -1))
    elif key in ('left arrow', 'a'):
        try_set_direction(Vec2(-1, 0))
    elif key in ('right arrow', 'd'):
        try_set_direction(Vec2(1, 0))
    elif key == 'r':
        reset()


def update():
    global timer
    if not alive:
        return
    food.rotation.y += time.dt * 90
    timer += time.dt
    if timer >= speed_interval():
        timer = 0.0
        step()


reset()
app.run()
