from ursina import *
import random

GRID = 20

app = Ursina()
Window.title = '3D Snake'
Window.border = False

DirectionalLight(color=color.white, direction=Vec3(-0.3, -1, 0.3))

# board
board = Entity(model='plane', scale=(GRID, GRID, 1), color=color.dark_gray,
               texture='white_cube', texture_scale=(GRID, GRID))

# camera looking down at an angle
camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))


def cell_pos(cx, cz):
    return Vec3(cx - (GRID - 1) / 2, 0.5, cz - (GRID - 1) / 2)


snake = []
segment_entities = []
food = None
food_cell = None
direction = Vec3(1, 0, 0)
next_direction = direction
score = 0
alive = True
move_timer = 0

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
msg_text = Text(text='', origin=(0, 0), scale=2, color=color.red)


def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        food, food_cell = None, None
        alive = False
        msg_text.text = 'You win! Press R to restart'
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', color=color.green, scale=0.9, position=cell_pos(*food_cell))


def reset():
    global snake, segment_entities, food, food_cell, direction, next_direction
    global score, alive, move_timer
    for e in segment_entities:
        destroy(e)
    if food is not None:
        destroy(food)
    snake = [(GRID // 2, GRID // 2)]
    direction = Vec3(1, 0, 0)
    next_direction = direction
    score = 0
    alive = True
    move_timer = 0
    msg_text.text = ''
    score_text.text = 'Score: 0'
    head = Entity(model='cube', color=color.azure, scale=0.9, position=cell_pos(*snake[0]))
    segment_entities.append(head)
    spawn_food()


def step():
    global direction, next_direction, score, alive, food, food_cell, move_timer
    direction = next_direction
    hx, hz = snake[0]
    nx, nz = hx + direction.x, hz + direction.z

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        alive = False
        msg_text.text = 'Game Over! Press R to restart'
        return

    growing = food_cell is not None and (nx, nz) == food_cell
    body = snake if growing else snake[:-1]

    # self collision
    if (nx, nz) in body:
        alive = False
        msg_text.text = 'Game Over! Press R to restart'
        return

    snake.insert(0, (nx, nz))
    segment_entities.insert(0, Entity(model='cube', color=color.azure, scale=0.9,
                                      position=cell_pos(nx, nz)))

    if growing:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        food, food_cell = None, None
        spawn_food()
    else:
        snake.pop()
        destroy(segment_entities.pop())


def update():
    global next_direction, alive, move_timer

    cand = None
    if held_keys['up arrow'] or held_keys['w']:
        cand = Vec3(0, 0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        cand = Vec3(0, 0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        cand = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        cand = Vec3(1, 0, 0)

    # forbid reversing into itself
    if cand is not None and cand != -direction and cand != -next_direction:
        next_direction = cand

    if held_keys['r']:
        reset()

    if alive:
        move_timer += time.dt
        delay = max(0.07, 0.25 - score * 0.008)  # speed increases with score
        if move_timer >= delay:
            move_timer = 0
            step()


reset()
app.run()
