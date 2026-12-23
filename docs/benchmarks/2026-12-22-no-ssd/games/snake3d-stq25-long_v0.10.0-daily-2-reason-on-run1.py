from ursina import *
import random
import time

GRID = 20
OFF = (GRID - 1) / 2


def grid_pos(gx, gz):
    return Vec3(gx - OFF, 0.5, gz - OFF)


app = App()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera = Camera()
camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

# --- Board ---
Entity(model='plane', position=(0, 0, 0), scale=(GRID + 2, 1, GRID + 2),
       color=Color(0.25, 0.55, 0.25))

wall_color = Color(0.55, 0.35, 0.2)
Entity(model='cube', position=(0, 0.5, -OFF - 0.75), scale=(GRID + 1.5, 1, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.5, OFF + 0.75), scale=(GRID + 1.5, 1, 0.5), color=wall_color)
Entity(model='cube', position=(-OFF - 0.75, 0.5, 0), scale=(0.5, 1, GRID + 1.5), color=wall_color)
Entity(model='cube', position=(OFF + 0.75, 0.5, 0), scale=(0.5, 1, GRID + 1.5), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', parent=camera, position=(-0.85, 0.45),
                  scale=1.6, color=Color.white)
game_over_text = Text(text='', parent=camera, origin=(0, 0), scale=2.5,
                      color=Color.red, enabled=False)

# --- Food ---
food_entity = Entity(model='cube', scale=0.7, color=Color(0.95, 0.2, 0.2))

# --- Game state ---
snake = []
snake_entities = []
direction = Vec3(0, 0, 1)
pending_dir = Vec3(0, 0, 1)
food_cell = (0, 0)
score = 0
alive = True
step_delay = 0.25
last_step = 0.0


def spawn_segment():
    e = Entity(model='cube', scale=0.9, color=Color(0.1, 0.8, 0.3))
    snake_entities.append(e)


def spawn_food():
    global food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        game_over()
        return
    food_cell = random.choice(free)
    food_entity.position = grid_pos(*food_cell)


def update_score():
    score_text.text = f'Score: {score}'


def game_over():
    global alive
    alive = False
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    game_over_text.enabled = True


def reset_game():
    global snake, direction, pending_dir, score, alive, step_delay, last_step
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = Vec3(0, 0, 1)
    pending_dir = direction
    score = 0
    alive = True
    step_delay = 0.25
    last_step = time.time()
    for g in snake:
        spawn_segment()
        snake_entities[-1].position = grid_pos(*g)
    spawn_food()
    game_over_text.enabled = False
    update_score()


def set_dir(dx, dz):
    if (dx, dz) != (-direction.x, -direction.z):
        global pending_dir
        pending_dir = Vec3(dx, 0, dz)


def step():
    global direction, alive, score, step_delay
    direction = pending_dir
    hx, hz = snake[0]
    nx, nz = hx + direction.x, hz + direction.z

    # wall or self collision
    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake:
        game_over()
        return

    snake.insert(0, (nx, nz))
    spawn_segment()

    if (nx, nz) == food_cell:
        score += 1
        update_score()
        step_delay = max(0.06, 0.25 - score * 0.004)
        spawn_food()
    else:
        snake.pop()
        snake_entities[-1].destroy()
        snake_entities.pop()

    for i, (gx, gz) in enumerate(snake):
        snake_entities[i].position = grid_pos(gx, gz)
    snake_entities[0].color = Color(0.05, 1.0, 0.4)


def update():
    if held_keys['arrow up'] or held_keys['w']:
        set_dir(0, 1)
    if held_keys['arrow down'] or held_keys['s']:
        set_dir(0, -1)
    if held_keys['arrow left'] or held_keys['a']:
        set_dir(-1, 0)
    if held_keys['arrow right'] or held_keys['d']:
        set_dir(1, 0)

    if held_keys['r'] and not alive:
        reset_game()

    # animate food
    food_entity.scale = 0.7 + 0.1 * sin(time.time() * 6)

    if alive and time.time() - last_step >= step_delay:
        last_step = time.time()
        step()


reset_game()
app.run()
