from ursina import *
import random

GRID = 20
START_INTERVAL = 0.22      # seconds per step at start
MIN_INTERVAL = 0.07        # fastest allowed step time
SPEEDUP_PER_FOOD = 0.006   # time shaved off per food eaten


def cell_to_world(gx, gy):
    return Vec3(gx - (GRID - 1) / 2, 0.5, gy - (GRID - 1) / 2)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False

# ---------- board ----------
board = Entity(model='plane', scale=(GRID, 1, GRID),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(55, 80, 55), collider='box')

# decorative walls
thick = 0.5
off = GRID / 2 + thick / 2
for pos, scl in [((0, 0, -off), (GRID + 2 * thick, 1, thick)),
                 ((0, 0, off),  (GRID + 2 * thick, 1, thick)),
                 ((-off, 0, 0), (thick, 1, GRID)),
                 ((off, 0, 0),  (thick, 1, GRID))]:
    Entity(model='cube', scale=scl, origin_y=0.5,
           position=(pos[0], 0, pos[2]), color=color.rgb(180, 60, 60))

# ---------- camera ----------
camera.position = (0, 24, -19)
camera.rotation = (52, 0, 0)

# ---------- entities ----------
food = Entity(model='cube', scale=0.8, color=color.red, origin_y=0)

score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, color=color.white)
over_text = Text(text='GAME OVER\nPress R to restart',
                 origin=(0, 0), position=(0, 0), scale=2.5,
                 color=color.orange, visible=False)

# ---------- state ----------
snake = []
body_entities = []
direction = (1, 0)
pending = (1, 0)
alive = True
score = 0
interval = START_INTERVAL
move_timer = 0
food_cell = (0, 0)


def place_body():
    for i, seg in enumerate(body_entities):
        seg.position = cell_to_world(*snake[i])


def spawn_food():
    global food_cell
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in snake]
    if not free:
        game_over('YOU WIN!\nPress R to play again')
        return
    food_cell = random.choice(free)
    food.position = cell_to_world(*food_cell)


def game_over(msg='GAME OVER\nPress R to restart'):
    global alive
    alive = False
    over_text.text = msg
    over_text.visible = True


def reset():
    global snake, body_entities, direction, pending
    global alive, score, interval, move_timer
    for e in body_entities:
        destroy(e)
    snake = [(12, 10), (11, 10), (10, 10)]
    body_entities = []
    for i, cell in enumerate(snake):
        c = color.lerp(color.rgb(120, 255, 120), color.green, i / 4)
        e = Entity(model='cube', scale=0.9, color=c, origin_y=0)
        e.position = cell_to_world(*cell)
        body_entities.append(e)
    direction = pending = (1, 0)
    alive = True
    score = 0
    interval = START_INTERVAL
    move_timer = 0
    over_text.visible = False
    score_text.text = 'Score: 0'
    spawn_food()


def get_input():
    if held_keys['up arrow'] or held_keys['w']:
        return (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        return (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        return (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        return (1, 0)
    return None


def step():
    global direction, pending, snake, body_entities
    global interval, score, move_timer, alive

    direction = pending
    hx, hy = snake[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if not (0 <= nx < GRID and 0 <= ny < GRID):
        game_over()
        return

    eating = (nx, ny) == food_cell
    body = snake if eating else snake[:-1]

    # self collision
    if (nx, ny) in body:
        game_over()
        return

    snake.insert(0, (nx, ny))
    if eating:
        score += 1
        interval = max(MIN_INTERVAL, interval - SPEEDUP_PER_FOOD)
        score_text.text = 'Score: %d' % score
        e = Entity(model='cube', scale=0.9, color=color.green, origin_y=0)
        body_entities.append(e)
        spawn_food()
    else:
        snake.pop()

    place_body()
    move_timer = interval


def update():
    if held_keys['r']:
        reset()
        return

    if alive:
        d = get_input()
        if d and not (d[0] == -direction[0] and d[1] == -direction[1]):
            pending = d

        move_timer -= time.dt
        if move_timer <= 0:
            step()

    # food animation
    food.y = 0.5 + sin(time.real_time * 4) * 0.15
    food.rotation_y += time.dt * 90


reset()
app.run()
