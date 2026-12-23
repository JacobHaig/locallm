from ursina import *
import random
import math

GRID = 20
app = Ursina()

camera.position = (0, 21, -15)
camera.fov = 55
camera.look_at(Vec3(0, 0, 1))

board = Entity(model='cube', scale=(20, 0.4, 20), color=color.black, position=(0, -0.2, 0))
for b in range(-10, 11):
    Entity(model='cube', scale=(20, 0.03, 0.07), color=color.gray, position=(0, 0.02, b))
    Entity(model='cube', scale=(0.07, 0.03, 20), color=color.gray, position=(b, 0.02, 0))

score_text = Text(text='Score: 0', position=(0, 0.43), scale=2.5, color=color.white)
game_over_text = Text(text='Game Over\nPress R to restart', position=(0, 0.0), scale=4, color=color.white, enabled=False)

snake_cells = []
segments = []
food_cell = None
food_entity = None
score = 0
running = False
current_dir = (1, 0)
pending_dir = (1, 0)
step_timer = 0.0
step_interval = 0.20
anim_time = 0.0


def cell_to_world(cell):
    i, j = cell
    return Vec3(i - 9.5, 0.45, j - 9.5)


def rand_free_cell(occupied):
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    if not free:
        return None
    return random.choice(free)


def make_segment(cell, is_head=False):
    return Entity(
        model='cube',
        scale=(0.82, 0.72, 0.82),
        color=(color.yellow if is_head else color.green),
        position=cell_to_world(cell)
    )


def destroy_entities(entities):
    for e in entities:
        if e is not None:
            e.destroy()


def spawn_food():
    global food_cell, food_entity
    occupied = set(snake_cells)
    food_cell = rand_free_cell(occupied)
    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    if food_cell is not None:
        food_entity = Entity(
            model='cube',
            scale=(0.72, 0.72, 0.72),
            color=color.red,
            position=cell_to_world(food_cell)
        )
    return food_cell is not None


def update_score_text():
    score_text.text = f'Score: {score}'


def show_game_over(msg):
    game_over_text.text = msg
    game_over_text.enabled = True


def hide_game_over():
    game_over_text.enabled = False


def reset():
    global snake_cells, segments, food_cell, food_entity, score, running
    global current_dir, pending_dir, step_timer, step_interval

    destroy_entities(segments)
    segments = []

    if food_entity is not None:
        food_entity.destroy()
        food_entity = None
    food_cell = None

    snake_cells = [(10, 9), (9, 9), (8, 9)]
    current_dir = (1, 0)
    pending_dir = (1, 0)
    score = 0
    running = True
    step_timer = 0.0
    step_interval = 0.20

    for idx, cell in enumerate(snake_cells):
        segments.append(make_segment(cell, is_head=(idx == 0)))

    update_score_text()
    hide_game_over()

    if not spawn_food():
        running = False
        show_game_over('Board full!\nPress R to restart')


def game_over(msg):
    global running
    if not running:
        return
    running = False
    show_game_over(msg)


def move_step():
    global current_dir, snake_cells, segments, score, step_interval

    current_dir = pending_dir
    head_i, head_j = snake_cells[0]
    new_i = head_i + current_dir[0]
    new_j = head_j + current_dir[1]
    new_head = (new_i, new_j)

    if new_i < 0 or new_i >= GRID or new_j < 0 or new_j >= GRID:
        game_over('Game Over\nPress R to restart')
        return

    is_eating = food_cell is not None and new_head == food_cell
    tail = snake_cells[-1]
    body_without_head = snake_cells[1:]
    forbidden = set(body_without_head)
    if not is_eating:
        forbidden.discard(tail)

    if new_head in forbidden:
        game_over('Game Over\nPress R to restart')
        return

    old_cells = snake_cells
    old_count = len(snake_cells)

    if is_eating:
        new_cells = [new_head] + old_cells
        score += 1
        step_interval = max(0.075, 0.20 - score * 0.008)
        update_score_text()
    else:
        new_cells = [new_head] + old_cells[:-1]

    for idx in range(old_count):
        segments[idx].position = cell_to_world(new_cells[idx])

    if is_eating:
        new_tail = make_segment(new_cells[old_count], is_head=False)
        segments.append(new_tail)

    for idx, seg in enumerate(segments):
        seg.color = color.yellow if idx == 0 else color.green

    snake_cells = new_cells

    if is_eating:
        if not spawn_food():
            game_over('Board full!\nPress R to restart')


def input(key):
    key_name = str(key).lower()

    dirs = {
        'a': (-1, 0),
        'left': (-1, 0),
        'arrow_left': (-1, 0),
        'left arrow': (-1, 0),
        'd': (1, 0),
        'right': (1, 0),
        'arrow_right': (1, 0),
        'right arrow': (1, 0),
        'w': (0, 1),
        'up': (0, 1),
        'arrow_up': (0, 1),
        'up arrow': (0, 1),
        's': (0, -1),
        'down': (0, -1),
        'arrow_down': (0, -1),
        'down arrow': (0, -1),
    }

    if key_name in dirs:
        new_dir = dirs[key_name]
        if running and not (new_dir[0] == -pending_dir[0] and new_dir[1] == -pending_dir[1]):
            pending_dir = new_dir

    if key_name == 'r':
        reset()


def update(dt):
    global step_timer, anim_time

    anim_time += dt

    if food_entity is not None and food_cell is not None:
        food_entity.y = 0.45 + math.sin(anim_time * 5.0) * 0.12

    if not running:
        return

    step_timer += dt
    if step_timer >= step_interval:
        step_timer = 0.0
        move_step()


reset()
app.run()
