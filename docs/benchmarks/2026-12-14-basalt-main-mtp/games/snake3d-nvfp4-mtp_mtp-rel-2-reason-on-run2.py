from ursina import *
import random

GRID_SIZE = 20


def cell_pos(cell):
    x, z = cell
    return Vec3((x - (GRID_SIZE - 1) / 2) * 1.0, 0.5, (z - (GRID_SIZE - 1) / 2) * 1.0)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# --- scene ---
floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE), y=0,
               texture='white_cube', color=color.rgb(46, 125, 50), double_sided=True)

wall_color = color.rgb(93, 64, 55)
half = GRID_SIZE / 2
walls = [((0, 0.5, half + 0.5), (GRID_SIZE + 2, 1, 1)),
         ((0, 0.5, -half - 0.5), (GRID_SIZE + 2, 1, 1)),
         ((half + 0.5, 0.5, 0), (1, 1, GRID_SIZE)),
         ((-half - 0.5, 0.5, 0), (1, 1, GRID_SIZE))]
for pos, scl in walls:
    Entity(model='cube', position=pos, scale=scl, color=wall_color, collider=None)

camera.position = (0, 22, -18)
camera.rotation = (52, 0, 0)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                 position=(-0.85, -0.46), scale=1.2, color=color.white)
game_over_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=3,
                      color=color.red, enabled=False)

# --- game objects ---
food = Entity(model='cube', scale=0.8, color=color.red, y=0.5)

snake_entities = []
cells = []
occupied = set()

direction = Vec3(1, 0, 0)
pending_direction = direction
score = 0
speed = 4.0
step_timer = 0.0
alive = True


def spawn_food():
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game(won=True)
        return
    cell = random.choice(free)
    food.cell = cell
    food.position = cell_pos(cell)


def reset_game():
    global direction, pending_direction, score, speed, step_timer, alive, cells
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    cells.clear()
    occupied.clear()

    start = GRID_SIZE // 2
    for x in range(start, start - 4, -1):
        seg = Entity(model='cube', scale=0.9, color=color.green,
                     position=cell_pos((x, start)))
        snake_entities.append(seg)
        cells.append((x, start))
        occupied.add((x, start))

    direction = Vec3(1, 0, 0)
    pending_direction = direction
    score = 0
    speed = 4.0
    step_timer = 0.0
    alive = True
    game_over_text.enabled = False
    score_text.text = 'Score: 0'
    spawn_food()


def end_game(won=False):
    global alive
    alive = False
    if won:
        game_over_text.text = f'You WIN!  Score: {score}\nPress R to restart'
    else:
        game_over_text.text = f'Game Over!  Score: {score}\nPress R to restart'
    game_over_text.enabled = True


def step():
    global direction, pending_direction, score, speed, alive
    direction = pending_direction
    hx, hz = cells[-1]
    nx, nz = hx + int(direction.x), hz + int(direction.z)

    # wall collision
    if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
        end_game()
        return

    new_cell = (nx, nz)
    will_grow = (new_cell == food.cell)

    # self collision (tail cell is safe if it moves away this step)
    tail_safe = (not will_grow) and new_cell == cells[0]
    if new_cell in occupied and not tail_safe:
        end_game()
        return

    # move tail
    if not will_grow:
        tail_cell = cells.pop(0)
        occupied.discard(tail_cell)
        destroy(snake_entities.pop(0))

    # add new head
    head = Entity(model='cube', scale=0.95, color=color.lime,
                  position=cell_pos(new_cell))
    snake_entities.append(head)
    cells.append(new_cell)
    occupied.add(new_cell)

    if will_grow:
        score += 1
        speed = min(4.0 + score * 0.25, 12.0)
        score_text.text = f'Score: {score}'
        spawn_food()


DIRS = {
    'up arrow': Vec3(0, 0, 1), 'w': Vec3(0, 0, 1),
    'down arrow': Vec3(0, 0, -1), 's': Vec3(0, 0, -1),
    'left arrow': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
    'right arrow': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
}


def input(key):
    global pending_direction, alive
    if key in DIRS and alive:
        new = DIRS[key]
        if new != -direction and new != -pending_direction:
            pending_direction = new
    if key == 'r':
        reset_game()


def update():
    global step_timer
    # animate food
    food.rotation_y += time.dt * 120
    food.y = 0.5 + abs(sin(time.time() * 4)) * 0.25

    if not alive:
        return
    step_timer += time.dt
    interval = 1.0 / speed
    if step_timer >= interval:
        step_timer -= interval
        step()


reset_game()
app.run()
