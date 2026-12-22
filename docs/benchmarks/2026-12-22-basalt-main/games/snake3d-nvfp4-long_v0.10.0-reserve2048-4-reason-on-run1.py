from ursina import *
import random

GRID = 20

app = Ursina(development_mode=False)
window.title = '3D Snake  -  Arrow keys / WASD to steer, R to restart'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- Scene ----------------
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.from_hex('#2f8f2f'))
for pos, scl in [((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1)),
                 ((0, 0.5,  GRID / 2 + 0.5), (GRID + 2, 1, 1)),
                 ((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID)),
                 (( GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID))]:
    Entity(model='cube', position=pos, scale=scl, color=color.from_hex('#555555'), collider=None)

camera.position = (0, 24, -20)
camera.rotation = (52, 0, 0)

score_text = Text(text='', position=(-0.85, 0.45), parent=camera, scale=1.6, color=color.white)
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.05), parent=camera,
                 origin=(0, 0), scale=2.5, color=color.red)
over_text.enabled = False

food = Entity(model='cube', scale=0.8, color=color.red)

# ---------------- Game state ----------------
snake = []
segments = []          # one cube entity per snake segment
dir_vec = (0, 1)
pending_dir = (0, 1)
food_pos = (0, 0)
eaten = 0
game_over = False
move_timer = 0.0

def pos_of(gx, gz):
    return (gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)

def step_interval():
    return max(0.07, 0.25 - eaten * 0.004)

def spawn_food():
    global food_pos
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    food_pos = random.choice(free) if free else snake[0]
    food.position = pos_of(*food_pos)

def add_segment_entity():
    e = Entity(model='cube', scale=0.95, color=color.green)
    segments.append(e)

def reset_game():
    global snake, dir_vec, pending_dir, eaten, game_over, move_timer
    for e in segments:
        destroy(e)
    segments.clear()
    snake = [(10, 10), (10, 9), (10, 8)]
    dir_vec = (0, 1)
    pending_dir = (0, 1)
    eaten = 0
    game_over = False
    move_timer = 0.0
    over_text.enabled = False
    spawn_food()
    for i, (gx, gz) in enumerate(snake):
        add_segment_entity()
        segments[i].position = pos_of(gx, gz)
        segments[i].color = color.lime if i == 0 else color.green
    update_score()

def update_score():
    score_text.text = 'Score: %d' % eaten

def end_game():
    global game_over
    game_over = True
    over_text.enabled = True

def step():
    global dir_vec, eaten, food_pos
    dir_vec = pending_dir
    head = snake[0]
    new = (head[0] + dir_vec[0], head[1] + dir_vec[1])

    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
        end_game()
        return

    will_grow = (new == food_pos)
    body = snake if will_grow else snake[:-1]
    if new in body:
        end_game()
        return

    snake.insert(0, new)
    if will_grow:
        eaten += 1
        update_score()
        add_segment_entity()
        spawn_food()
    else:
        snake.pop()

    for i, e in enumerate(segments):
        e.position = pos_of(*snake[i])
        e.color = color.lime if i == 0 else color.green
    food.position = pos_of(*food_pos)

# ---------------- Input ----------------
directions = {
    'up': (0, 1), 'w': (0, 1),
    'down': (0, -1), 's': (0, -1),
    'left': (-1, 0), 'a': (-1, 0),
    'right': (1, 0), 'd': (1, 0),
}

def input(key):
    if key in directions:
        new = directions[key]
        if new[0] != -dir_vec[0] or new[1] != -dir_vec[1]:  # no 180-degree turns
            pending_dir = new
    if key == 'r':
        reset_game()

# ---------------- Main loop ----------------
def update():
    food.rotation_y += time.dt * 120
    food.y = 0.7 + math.sin(time.real_time * 3) * 0.12
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= step_interval():
        move_timer = 0.0
        step()

reset_game()
app.run()
