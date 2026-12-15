from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(30, 30, 45)
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle
camera.position = (0, 26, -20)
camera.rotation = (58, 0, 0)

# Ground
ground = Entity(model='plane', scale=(GRID, 1, GRID),
                texture='white_cube', texture_scale=(GRID, GRID),
                color=color.dark_gray, y=-0.5)

# Boundary walls
for pos, scale in [((0, GRID / 2 + 0.25), (GRID + 1, 0.5)),
                   ((0, -GRID / 2 - 0.25), (GRID + 1, 0.5)),
                   ((GRID / 2 + 0.25, 0), (0.5, GRID + 1)),
                   ((-GRID / 2 - 0.25, 0), (0.5, GRID + 1))]:
    Entity(model='cube', position=(pos[0], 0, pos[1]),
           scale=(scale[0], 1, scale[1]), color=color.rgb(90, 90, 130))

# Food
food = Entity(model='cube', scale=0.7, color=color.red, y=0)
food.enabled = False
food_cell = None

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=2, color=color.white)
over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                 position=(0, 0), scale=2.5, color=color.orange)
over_text.enabled = False

game_over = False
score = 0
delay = 0.22
timer = 0
snake = []
direction = Vec3(0, 0, 1)
queued_direction = direction


def to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5)


def cell_of(entity):
    return (int(round(entity.position.x + GRID / 2 - 0.5)),
            int(round(entity.position.z + GRID / 2 - 0.5)))


def add_segment(x, z, head=False):
    e = Entity(model='cube',
               scale=0.95 if head else 0.9,
               position=to_world(x, z),
               color=color.lime if head else color.green)
    snake.append(e)
    return e


def spawn_food():
    global food_cell
    taken = {cell_of(e) for e in snake}
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in taken]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    food.position = to_world(*food_cell)
    food.enabled = True


def reset():
    global game_over, score, delay, timer, direction, queued_direction
    for e in snake:
        destroy(e)
    snake.clear()
    game_over = False
    score = 0
    delay = 0.22
    timer = 0
    direction = Vec3(0, 0, 1)
    queued_direction = direction
    over_text.enabled = False
    score_text.text = 'Score: 0'
    cx, cz = GRID // 2, GRID // 2
    for i in range(3):
        add_segment(cx - i, cz, head=(i == 0))
    spawn_food()


def end_game():
    global game_over
    game_over = True
    over_text.enabled = True
    food.enabled = False


def step():
    global score, delay
    direction = queued_direction
    hx, hz = cell_of(snake[0])
    hx += int(direction.x)
    hz += int(direction.z)

    # Wall collision
    if not (0 <= hx < GRID and 0 <= hz < GRID):
        end_game()
        return

    eating = (hx == food_cell[0] and hz == food_cell[1])

    # Self collision (tail cell frees up if not eating)
    cells = {cell_of(e) for e in snake}
    if not eating:
        cells.discard(cell_of(snake[-1]))
    if (hx, hz) in cells:
        end_game()
        return

    # Move: new head at front
    snake.insert(0, add_segment(hx, hz, head=True))

    if eating:
        score += 1
        score_text.text = 'Score: ' + str(score)
        delay = max(0.07, 0.22 - score * 0.006)
        spawn_food()
    else:
        destroy(snake.pop())


def input(key):
    global direction, queued_direction
    if key == 'r':
        reset()
        return
    if game_over:
        return
    dirs = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs:
        dx, dz = dirs[key]
        # Prevent reversing into yourself
        if (dx, dz) != (-int(direction.x), -int(direction.z)):
            queued_direction = Vec3(dx, 0, dz)


def update():
    global timer
    if game_over:
        return
    food.rotation_y += time.dt * 90
    timer += time.dt
    if timer >= delay:
        timer = 0
        step()


reset()
app.run()
