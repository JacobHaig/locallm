from ursina import *
import random

GRID = 20
HALF = GRID // 2

app = Ursina()
window.title = '3D Snake'
scene.background.color = color.rgb(15, 15, 30)

if application.player:
    application.player.enabled = False
mouse.visible = False

DirectionalLight(rotation=(50, -30, 0), shadows=True)

# ---------------- board ----------------
for x in range(GRID):
    for z in range(GRID):
        c = color.rgb(58, 125, 68) if (x + z) % 2 == 0 else color.rgb(46, 100, 54)
        Entity(model='plane', scale=(1, 1, 1),
               position=(x - HALF + 0.5, 0, z - HALF + 0.5), color=c)

wall_color = color.rgb(130, 90, 60)
walls = [
    ((0, 0.5, HALF + 0.5), (GRID + 2, 1, 1)),
    ((0, 0.5, -HALF - 0.5), (GRID + 2, 1, 1)),
    ((HALF + 0.5, 0.5, 0), (1, 1, GRID + 2)),
    ((-HALF - 0.5, 0.5, 0), (1, 1, GRID + 2)),
]
for pos, sc in walls:
    Entity(model='cube', position=pos, scale=sc, color=wall_color)

# ---------------- camera ----------------
camera.position = (0, 24, -18)
camera.look_at(Vec3(0, 0, 2))

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(-0.5, 0.5),
                      position=(0.5, 0.5), scale=2.5, color=color.red, enabled=False)

# ---------------- game objects ----------------
HEAD_COLOR = color.lime
BODY_COLOR = color.rgb(0, 160, 60)

snake = []
food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red, position=(0, 0.45, 0))

direction = Vec3(1, 0, 0)
pending_direction = Vec3(1, 0, 0)
snake_cells = []
food_pos = (5, 5)
score = 0
alive = True
move_interval = 0.22
timer = 0.0


def world(x, z):
    return Vec3(x - HALF + 0.5, 0.45, z - HALF + 0.5)


def spawn_food():
    global food_pos
    occupied = set(snake_cells)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    food_pos = random.choice(free)
    food.position = world(*food_pos)


def reset():
    global direction, pending_direction, snake_cells, score, alive
    global move_interval, timer
    for e in snake:
        destroy(e)
    snake = []
    snake_cells = [(3, 0), (2, 0), (1, 0)]  # head first, moving in +x
    for i, (x, z) in enumerate(snake_cells):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=world(x, z),
                   color=HEAD_COLOR if i == 0 else BODY_COLOR)
        snake.append(e)
    direction = Vec3(1, 0, 0)
    pending_direction = Vec3(1, 0, 0)
    score = 0
    alive = True
    move_interval = 0.22
    timer = 0.0
    game_over_text.enabled = False
    spawn_food()
    score_text.text = 'Score: 0'


def step():
    global direction, alive, score, move_interval
    direction = pending_direction
    hx, hz = snake_cells[0]
    nx, nz = hx + int(direction.x), hz + int(direction.z)

    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake_cells:
        alive = False
        game_over_text.enabled = True
        return

    eaten = (nx, nz) == food_pos

    if not eaten:
        tail = snake.pop()
        destroy(tail)
        snake_cells.pop()

    if snake:
        snake[0].color = BODY_COLOR

    new_head = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=world(nx, nz),
                      color=HEAD_COLOR)
    snake.insert(0, new_head)
    snake_cells.insert(0, (nx, nz))

    if eaten:
        score += 1
        move_interval = max(0.07, move_interval * 0.95)
        spawn_food()


def on_key(key):
    if key == 'r':
        reset()
        return
    if not alive:
        return
    dirs = {
        'w': Vec3(0, 0, 1), 'up arrow': Vec3(0, 0, 1),
        's': Vec3(0, 0, -1), 'down arrow': Vec3(0, 0, -1),
        'a': Vec3(-1, 0, 0), 'left arrow': Vec3(-1, 0, 0),
        'd': Vec3(1, 0, 0), 'right arrow': Vec3(1, 0, 0),
    }
    if key in dirs:
        new = dirs[key]
        if new.x == -pending_direction.x and new.z == -pending_direction.z:
            return  # no reversing
        pending_direction.x = new.x
        pending_direction.z = new.z


def update():
    global timer
    if not alive:
        return
    food.rotation_y += 120 * time.dt
    food.y = 0.45 + math.sin(time.real_time * 4) * 0.12

    timer += time.dt
    if timer >= move_interval:
        timer = 0.0
        step()

    score_text.text = f'Score: {score}'


reset()
app.run()
