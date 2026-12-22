from ursina import *
import random

GRID_SIZE = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
EditorCamera(active=False)

camera.position = (0, 24, -18)
camera.rotation = (55, 0, 0)

# Floor
floor = Entity(model='cube', scale=(GRID_SIZE, 0.5, GRID_SIZE),
               position=(0, -0.25, 0), color=color.rgb(35, 85, 45))

# Walls
wall_color = color.rgb(90, 90, 100)
for pos, scale in [((0, 0.5, -GRID_SIZE / 2 - 0.5), (GRID_SIZE + 2, 1, 1)),
                   ((0, 0.5,  GRID_SIZE / 2 + 0.5), (GRID_SIZE + 2, 1, 1)),
                   ((-GRID_SIZE / 2 - 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
                   (( GRID_SIZE / 2 + 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2))]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)

def cell_to_world(x, z):
    return (x - (GRID_SIZE - 1) / 2, 0.5, z - (GRID_SIZE - 1) / 2)

snake_cells = []
snake_entities = []
food = None
food_cell = None
direction = Vec3(0, 0, 1)
pending_direction = None
score = 0
game_over = False
step_timer = 0.0

def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in snake_cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.8, color=color.rgb(220, 50, 50))
    food.position = cell_to_world(*food_cell)

def make_segment(cell, is_head=False):
    e = Entity(model='cube', scale=0.9,
               color=color.rgb(60, 220, 90) if is_head else color.rgb(30, 160, 70),
               position=cell_to_world(*cell))
    return e

def reset_game():
    global snake_cells, snake_entities, direction, pending_direction
    global score, game_over, step_timer, food_cell
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake_cells = [(GRID_SIZE // 2, GRID_SIZE // 2 - 1),
                   (GRID_SIZE // 2, GRID_SIZE // 2 - 2),
                   (GRID_SIZE // 2, GRID_SIZE // 2 - 3)]
    direction = Vec3(0, 0, 1)
    pending_direction = None
    score = 0
    game_over = False
    step_timer = 0.0
    for i, cell in enumerate(snake_cells):
        snake_entities.append(make_segment(cell, is_head=(i == 0)))
    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    game_over_text.enabled = False

def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER - press R to restart'
    game_over_text.enabled = True

def step_time():
    return max(0.07, 0.22 - score * 0.007)

def set_direction(new_dir):
    global pending_direction
    if new_dir != -direction and new_dir != -pending_direction if pending_direction else new_dir != -direction:
        pending_direction = new_dir

def do_step():
    global direction, pending_direction, snake_cells, score
    if pending_direction is not None:
        direction = pending_direction
        pending_direction = None

    new_head = (snake_cells[0][0] + int(direction.x),
                snake_cells[0][2] + int(direction.z))

    eating = (food_cell is not None and new_head == food_cell)

    # wall collision
    x, z = new_head
    if x < 0 or x >= GRID_SIZE or z < 0 or z >= GRID_SIZE:
        end_game()
        return

    if eating:
        new_cells = [new_head] + snake_cells
    else:
        new_cells = [new_head] + snake_cells[:-1]

    # self collision
    if new_head in new_cells:
        end_game()
        return

    snake_cells = new_cells
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        snake_entities.append(make_segment(snake_cells[-1]))
        spawn_food()
    else:
        pass  # cells shrank, entity count handled below

    # remove extra tail entity if snake didn't grow
    while len(snake_entities) > len(snake_cells):
        destroy(snake_entities.pop())

    # head entity color stays; just update positions
    for i, e in enumerate(snake_entities):
        e.position = cell_to_world(*snake_cells[i])

def update():
    global step_timer
    if game_over:
        if held_keys['r']:
            reset_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        set_direction(Vec3(0, 0, 1))
    if held_keys['down arrow'] or held_keys['s']:
        set_direction(Vec3(0, 0, -1))
    if held_keys['left arrow'] or held_keys['a']:
        set_direction(Vec3(-1, 0, 0))
    if held_keys['right arrow'] or held_keys['d']:
        set_direction(Vec3(1, 0, 0))
    if held_keys['r']:
        reset_game()
        return

    if food is not None:
        food.rotation_y += time.dt * 120

    step_timer += time.dt
    if step_timer >= step_time():
        step_timer = 0.0
        do_step()

reset_game()
app.run()
