from ursina import *
import random

GRID = 20

app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.main_camera.enabled = False
mouse.cursor.visible = False


def cell_pos(cell):
    return (cell[0] - GRID // 2 + 0.5, 0.5, cell[1] - GRID // 2 + 0.5)


# --- environment ---
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(30, 90, 40))
Entity(model='plane', scale=(GRID + 2, 1, GRID + 2), y=-0.05, color=color.rgb(15, 45, 20))

wall_color = color.rgb(140, 90, 50)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(-GRID / 2 - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(GRID / 2 + 0.5, 0.5, 0), color=wall_color)

# --- camera looking down at an angle ---
camera = Camera()
camera.position = (0, 22, -16)
camera.look_at(Vec3(0, 0, 0))

# --- UI ---
score_text = Text('Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
game_over_text = Text('', position=(0, 0), origin=(0, 0), scale=1.6,
                      color=color.red, enabled=False)

# --- game state ---
snake = []
cubes = []
direction = (0, 1)
food = None
food_entity = None
alive = True
score = 0
move_timer = 0.0
BASE_SPEED = 0.28
MIN_SPEED = 0.07


def current_speed():
    return max(MIN_SPEED, BASE_SPEED - score * 0.006)


def update_score_text():
    score_text.text = f'Score: {score}'


def add_cube(cell, is_head=False):
    return Entity(model='cube', scale=0.95, position=cell_pos(cell),
                  color=color.lime if is_head else color.green)


def spawn_food():
    global food, food_entity
    occupied = set(snake)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if not free:
        game_over()
        return
    food = random.choice(free)
    if food_entity:
        food_entity.position = cell_pos(food)
    else:
        food_entity = Entity(model='cube', scale=0.9,
                             position=cell_pos(food), color=color.red)


def game_over():
    global alive
    alive = False
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def reset():
    global snake, cubes, direction, alive, score, move_timer, food, food_entity
    for c in cubes:
        destroy(c)
    cubes = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2, GRID // 2 - 1),
             (GRID // 2, GRID // 2 - 2)]
    direction = (0, 1)
    alive = True
    score = 0
    move_timer = 0.0
    game_over_text.enabled = False
    for i, cell in enumerate(snake):
        cubes.append(add_cube(cell, is_head=(i == 0)))
    spawn_food()
    update_score_text()


def step():
    global alive, score
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over()
        return

    growing = (new_head == food)
    body_to_check = snake if growing else snake[:-1]
    # self collision
    if new_head in body_to_check:
        game_over()
        return

    snake.insert(0, new_head)
    new_cube = add_cube(new_head, is_head=True)
    new_cube.y = 1.2  # pop up animation handled below
    new_cube.animate_y(to=0.5, duration=0.15)
    cubes.insert(0, new_cube)
    if len(cubes) > 1:
        cubes[1].color = color.green
    cubes[0].color = color.lime

    if growing:
        score += 1
        update_score_text()
        spawn_food()
    else:
        tail = cubes.pop()
        destroy(tail)
        snake.pop()


def update():
    global direction, alive, move_timer
    if not alive:
        if held_keys['r']:
            reset()
        return

    if held_keys['w'] or held_keys['up']:
        if direction != (0, -1):
            direction = (0, 1)
    elif held_keys['s'] or held_keys['down']:
        if direction != (0, 1):
            direction = (0, -1)
    elif held_keys['a'] or held_keys['left']:
        if direction != (1, 0):
            direction = (-1, 0)
    elif held_keys['d'] or held_keys['right']:
        if direction != (-1, 0):
            direction = (1, 0)

    if food_entity:
        food_entity.rotation.y += time.dt * 120
        food_entity.y = 0.5 + abs(sin(time.time() * 4)) * 0.3

    move_timer -= time.dt
    if move_timer <= 0:
        move_timer = current_speed()
        step()


reset()
app.run()
