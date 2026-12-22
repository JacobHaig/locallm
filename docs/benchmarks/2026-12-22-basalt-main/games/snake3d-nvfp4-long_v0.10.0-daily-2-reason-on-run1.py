from ursina import *
import random
import math

GRID = 20
HALF = GRID / 2

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 21, 17)
camera.rotation = (50, 0, 0)

# lighting
sun = DirectionalLight()
sun.rotation = (50, -30, 0)

# board floor with checkerboard pattern
Entity(model='quad', scale=(GRID, GRID), rotation=(90, 0, 0), color=color.rgb(35, 70, 40))
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='quad', scale=1, rotation=(90, 0, 0),
                   position=(x - HALF + 0.5, 0.01, z - HALF + 0.5),
                   color=color.rgb(45, 90, 50))

# walls
wall_color = color.rgb(130, 90, 60)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -HALF - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5,  HALF + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 2), position=(-HALF - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 2), position=( HALF + 0.5, 0.5, 0), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.82, 0.42), scale=1.6, color=color.white)
hint_text = Text(text='Steer with Arrows / WASD', position=(-0.82, -0.45),
                 scale=1.1, color=color.rgba(255, 255, 255, 180))
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5), scale=2, color=color.red)

# game state
snake = []
segment_entities = []
direction = (0, -1)
queued_direction = (0, -1)
food_cell = None
food_entity = None
score = 0
alive = True
move_timer = 0.0


def world(cell):
    return Vec3(cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)


def make_segment(cell, is_head=False):
    return Entity(model='cube', scale=0.9, position=world(cell),
                  color=color.lime if is_head else color.green)


def spawn_food():
    global food_cell, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    food_cell = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.8, color=color.red)
    food_entity.position = world(food_cell)
    food_entity.y = 0.55


def new_game():
    global snake, segment_entities, direction, queued_direction
    global score, alive, move_timer, food_cell, food_entity
    for e in segment_entities:
        destroy(e)
    if food_entity is not None:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (10, 11), (10, 12)]
    segment_entities = [make_segment(c, i == 0) for i, c in enumerate(snake)]
    direction = (0, -1)
    queued_direction = (0, -1)
    score = 0
    alive = True
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    spawn_food()


def step_interval():
    # speed increases gradually with score
    return max(0.07, 0.18 - score * 0.005)


def die():
    global alive
    alive = False
    game_over_text.text = f'GAME OVER  -  Score: {score}\n\nPress R to restart'


def step():
    global direction, food_cell, score, alive
    direction = queued_direction
    hx, hz = snake[0]
    nx, nz = hx + direction[0], hz + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        die()
        return

    eating = (nx, nz) == food_cell
    body_to_check = snake if eating else snake[:-1]

    # self collision
    if (nx, nz) in body_to_check:
        die()
        return

    snake.insert(0, (nx, nz))
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        segment_entities.append(make_segment(snake[-1]))
        spawn_food()
    else:
        snake.pop()

    for i, e in enumerate(segment_entities):
        e.position = world(snake[i])
        e.color = color.lime if i == 0 else color.green


def update():
    global move_timer

    # animate food
    if food_entity is not None:
        food_entity.rotation_y += time.dt * 120
        food_entity.y = 0.55 + math.sin(time.time() * 5) * 0.1

    # restart
    if not alive and held_keys.get('r'):
        new_game()
        return

    if not alive:
        return

    # steering input
    nd = None
    if held_keys.get('up arrow') or held_keys.get('up') or held_keys.get('w'):
        nd = (0, -1)
    elif held_keys.get('down arrow') or held_keys.get('down') or held_keys.get('s'):
        nd = (0, 1)
    elif held_keys.get('left arrow') or held_keys.get('left') or held_keys.get('a'):
        nd = (-1, 0)
    elif held_keys.get('right arrow') or held_keys.get('right') or held_keys.get('d'):
        nd = (1, 0)

    if nd is not None and not (nd[0] == -direction[0] and nd[1] == -direction[1]):
        queued_direction = nd

    move_timer += time.dt
    if move_timer >= step_interval():
        move_timer = 0.0
        step()


new_game()
app.run()
