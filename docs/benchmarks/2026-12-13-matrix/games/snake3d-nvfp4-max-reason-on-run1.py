from ursina import *
import random

GRID = 20          # 20x20 board
HALF = GRID // 2
START_STEP = 0.22  # seconds per move at the beginning
MIN_STEP = 0.075   # fastest speed
SPEEDUP = 0.965    # speed multiplier applied after each food eaten

# grid cell -> world position
def cell_to_world(cx, cy):
    return Vec3(cx - HALF + 0.5, 0.5, cy - HALF + 0.5)

app = Ursina(title='3D Snake', borderless=False)
window.exit_button.visible = False
window.fps_counter.enabled = False

Direction = Entity()  # container for mutable globals

# ---------- board ----------
floor = Entity(model='plane', scale=GRID, color=color.from_hex('#3a7d44'),
               position=(0, 0, 0), double_sided=True)

for i in range(-HALF, HALF + 1):
    if i % 2 == 0:
        Entity(model='plane', scale=(GRID - 1, 1), color=color.rgba(255, 255, 255, 28),
               position=(i, 0.01, 0), double_sided=True)
        Entity(model='plane', scale=(1, GRID - 1), color=color.rgba(255, 255, 255, 28),
               position=(0, 0.01, i), double_sided=True)

wall_color = color.from_hex('#5d4037')
Entity(model='cube', scale=(GRID + 2, 1.4, 1), color=wall_color, position=(0, 0.7, -HALF - 0.5), collider='box')
Entity(model='cube', scale=(GRID + 2, 1.4, 1), color=wall_color, position=(0, 0.7,  HALF + 0.5), collider='box')
Entity(model='cube', scale=(1, 1.4, GRID), color=wall_color, position=(-HALF - 0.5, 0.7, 0), collider='box')
Entity(model='cube', scale=(1, 1.4, GRID), color=wall_color, position=( HALF + 0.5, 0.7, 0), collider='box')

# ---------- camera & light ----------
camera.position = (0, 24, -26)
camera.look_at(Vec3(0, 0, 0))
light = Entity(position=(10, 25, -10), color=color.color(0, 0, 1, 0.4))

# ---------- UI ----------
Text(text='Arrows / WASD to steer', origin=(0, 0), position=(-0.62, -0.94),
     scale=0.85, color=color.rgba(255, 255, 255, 160))
score_text = Text(text='Score: 0', position=(-0.88, 0.44), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
center_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3)

# ---------- game state ----------
def new_snake():
    cells = [(9, 10), (8, 10), (7, 10)]
    ents = [Entity(model='cube', scale=0.9, color=color.from_hex('#2ecc71' if i == 0 else '#27ae60'),
                   position=cell_to_world(*c)) for i, c in enumerate(cells)]
    return cells, ents

Direction.cells, Direction.snake_ents = new_snake()
Direction.direction = Vec3(1, 0, 0)
Direction.pending = Direction.direction
Direction.food = None
Direction.food_pos = None
Direction.score = 0
Direction.step_time = START_STEP
Direction.timer = 0.0
Direction.game_over = False

def spawn_food():
    occupied = set(Direction.cells)
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
    if not free:
        end_game()
        return
    Direction.food_pos = random.choice(free)
    if Direction.food is None:
        Direction.food = Entity(model='cube', scale=0.7, color=color.red,
                                position=cell_to_world(*Direction.food_pos))
    else:
        Direction.food.position = cell_to_world(*Direction.food_pos)

def end_game():
    Direction.game_over = True
    center_text.text = 'GAME OVER\nScore: %d\n\nPress R to restart' % Direction.score
    center_text.color = color.red

def restart():
    for e in Direction.snake_ents:
        destroy(e)
    if Direction.food:
        destroy(Direction.food)
        Direction.food = None
    Direction.cells, Direction.snake_ents = new_snake()
    Direction.direction = Vec3(1, 0, 0)
    Direction.pending = Direction.direction
    Direction.score = 0
    Direction.step_time = START_STEP
    Direction.timer = 0.0
    Direction.game_over = False
    center_text.text = ''
    score_text.text = 'Score: 0'
    spawn_food()

def step():
    Direction.direction = Direction.pending
    head = Direction.cells[0]
    new_head = (head[0] + int(Direction.direction.x), head[1] + int(Direction.direction.z))

    eating = (Direction.food_pos is not None and new_head == Direction.food_pos)

    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return
    body_check = Direction.cells if eating else Direction.cells[:-1]
    if new_head in body_check:
        end_game()
        return

    Direction.cells.insert(0, new_head)
    Direction.snake_ents[0].position = cell_to_world(*new_head)
    Direction.snake_ents[0].color = color.from_hex('#2ecc71')

    if eating:
        Direction.score += 1
        score_text.text = 'Score: %d' % Direction.score
        Direction.step_time = max(MIN_STEP, Direction.step_time * SPEEDUP)
        tail_cell = Direction.cells[-1]
        Direction.snake_ents.append(Entity(model='cube', scale=0.9,
                                           color=color.from_hex('#27ae60'),
                                           position=cell_to_world(*tail_cell)))
        spawn_food()
    else:
        tail = Direction.cells.pop()
        destroy(Direction.snake_ents.pop())

    Direction.snake_ents[0].color = color.from_hex('#2ecc71')

# ---------- input ----------
def input(key):
    if Direction.game_over:
        if key == 'r':
            restart()
        return
    opposites = {Vec3(1, 0, 0): Vec3(-1, 0, 0), Vec3(-1, 0, 0): Vec3(1, 0, 0),
                 Vec3(0, 0, 1): Vec3(0, 0, -1), Vec3(0, 0, -1): Vec3(0, 0, 1)}
    new_dir = None
    if key in ('up arrow', 'w'):
        new_dir = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        new_dir = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        new_dir = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        new_dir = Vec3(1, 0, 0)
    if new_dir and new_dir != opposites[Direction.direction]:
        Direction.pending = new_dir

# ---------- main loop ----------
def update():
    if Direction.game_over:
        return
    Direction.timer += time.dt
    while Direction.timer >= Direction.step_time and not Direction.game_over:
        Direction.timer -= Direction.step_time
        step()
    if Direction.food:
        Direction.food.rotation_y += 90 * time.dt
        Direction.food.rotation_x += 45 * time.dt

spawn_food()
app.run()
