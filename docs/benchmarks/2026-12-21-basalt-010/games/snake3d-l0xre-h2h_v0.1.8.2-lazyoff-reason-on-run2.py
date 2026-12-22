from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.16
MIN_INTERVAL = 0.06

app = Ursina()
window.color = color.rgb(25, 25, 35)
camera.position = (0, 18, 14)
camera.look_at(Vec3(0, 0, 0))

Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       texture_scale=(GRID, GRID), color=color.dark_gray, y=0, double_sided=True)


def make_wall(x, z, sx, sz):
    return Entity(model='cube', scale=(sx, 1.0, sz),
                  position=(x, 0.5, z), color=color.rgb(70, 70, 110))


make_wall(0, -GRID / 2 - 0.5, GRID + 2, 1)
make_wall(0, GRID / 2 + 0.5, GRID + 2, 1)
make_wall(-GRID / 2 - 0.5, 0, 1, GRID + 2)
make_wall(GRID / 2 + 0.5, 0, 1, GRID + 2)

score_text = Text(parent=camera.ui, origin=(0, 0), position=(-0.88, 0.44),
                  scale=1.4, text='Score: 0', color=color.white)
hint_text = Text(parent=camera.ui, origin=(0, 0), position=(-0.88, -0.44),
                 scale=1.0, text='Arrows / WASD to steer - R to restart',
                 color=color.gray)
game_over_text = Text(parent=camera.ui, origin=(0, 0), position=(0, 0),
                      scale=2.2, text='GAME OVER\nPress R to restart',
                      color=color.red, visible=False)

snake_entities = []
snake_cells = []
food = None
food_pos = None
direction = (0, 1)
pending_direction = (0, 1)
score = 0
move_timer = 0.0
game_over = False


def world_of(cell):
    return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


def make_snake_block(cell, head=False):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                  position=world_of(cell),
                  color=color.lime if head else color.green)


def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                  position=world_of(food_pos), color=color.red)
    food.rotation_y = 45


def end_game():
    global game_over
    game_over = True
    game_over_text.visible = True


def restart():
    global snake_entities, snake_cells, direction, pending_direction
    global score, move_timer, game_over, food
    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)
        food = None
    snake_entities = []
    snake_cells = []
    start = GRID // 2
    for i in range(3):
        cell = (start, start + i)
        snake_cells.append(cell)
        snake_entities.append(make_snake_block(cell, head=(i == 0)))
    direction = (0, -1)
    pending_direction = (0, -1)
    score = 0
    move_timer = 0.0
    game_over = False
    game_over_text.visible = False
    score_text.text = 'Score: 0'
    spawn_food()


def step():
    global direction, pending_direction, score, snake_cells

    direction = pending_direction
    hx, hz = snake_cells[0]
    nx, nz = hx + direction[0], hz + direction[1]

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    eating = (nx, nz) == food_pos
    cells_to_check = snake_cells if eating else snake_cells[:-1]
    if (nx, nz) in cells_to_check:
        end_game()
        return

    if eating:
        snake_cells.insert(0, (nx, nz))
        snake_entities.insert(0, make_snake_block(snake_cells[1]))
        score += 1
        score_text.text = 'Score: %d' % score
        spawn_food()
    else:
        destroy(snake_entities.pop())
        snake_cells.pop(0)
        snake_cells.insert(0, (nx, nz))

    for i in range(len(snake_entities) - 1, 0, -1):
        snake_entities[i].position = snake_entities[i - 1].position
    snake_entities[0].position = world_of((nx, nz))


def current_interval():
    return max(MIN_INTERVAL, BASE_INTERVAL - score * 0.004)


def update():
    global pending_direction, move_timer

    if held_keys['up arrow'] or held_keys['w']:
        key_dir = (0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        key_dir = (0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        key_dir = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        key_dir = (1, 0)
    else:
        key_dir = None

    if key_dir and key_dir != (-direction[0], -direction[1]):
        pending_direction = key_dir

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_interval():
        move_timer = 0.0
        step()


def input(key):
    if key == 'r':
        restart()


restart()
app.run()
