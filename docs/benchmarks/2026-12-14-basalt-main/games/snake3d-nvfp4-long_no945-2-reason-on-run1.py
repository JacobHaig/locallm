from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# ---------- Scene ----------
camera.position = (0, 24, -20)
camera.rotation = (50, 0, 0)

DirectionLight(y=10, rotation=(50, -30, 0), shadows=True)

floor = Entity(model='plane', scale=(GRID, 1, GRID),
               texture='checker', texture_scale=(GRID, GRID),
               color=color.from_hex('#2e7d32'))

wall_color = color.from_hex('#5d4037')
Entity(model='cube', position=(0, 0.5, -HALF - 1), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, HALF + 1),  scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(-HALF - 1, 0.5, 0), scale=(1, 1, GRID),     color=wall_color)
Entity(model='cube', position=(HALF + 1, 0.5, 0),  scale=(1, 1, GRID),     color=wall_color)

# ---------- State ----------
snake_cells = []
snake_entities = []
food = None
food_cell = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5,
                      color=color.red, background=True)


def cell_to_pos(cell):
    x, z = cell
    return (x - HALF, 0.5, z - HALF)


def add_segment(cell):
    e = Entity(model='cube', scale=0.95, position=cell_to_pos(cell),
               color=color.from_hex('#29b6f6'), collider='box')
    snake_entities.append(e)


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food:
        food.position = cell_to_pos(food_cell)
        food.enabled = True
    else:
        food = Entity(model='cube', scale=0.8, color=color.red,
                      position=cell_to_pos(food_cell))


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def restart():
    global snake_cells, snake_entities, food, food_cell, direction
    global next_direction, score, game_over, move_timer
    for e in snake_entities:
        e.destroy()
    if food:
        food.destroy()
        food = None
    snake_cells = []
    snake_entities = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    start_cell = (GRID // 2, GRID // 2)
    for i in range(3):
        cell = (start_cell[0] - i, start_cell[1])
        snake_cells.append(cell)
        add_segment(cell)
    spawn_food()


def step():
    global direction, score, game_over
    direction = next_direction
    head = snake_cells[0]
    new = (head[0] + direction[0], head[1] + direction[1])
    if (new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID
            or new in snake_cells):
        end_game()
        return
    snake_cells.insert(0, new)
    if new == food_cell:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment(new)
        spawn_food()
    else:
        snake_cells.pop()
        snake_entities.pop().destroy()
    for e, c in zip(snake_entities, snake_cells):
        e.position = cell_to_pos(c)


def update():
    global direction, next_direction, move_timer
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.6 + math.sin(time.time() * 4) * 0.1

    if game_over:
        if held_keys['r']:
            restart()
        return

    d = None
    if held_keys['up arrow'] or held_keys['w']:
        d = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        d = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        d = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        d = (1, 0)

    if d and not (d[0] == -direction[0] and d[1] == -direction[1]):
        next_direction = d

    interval = max(0.07, 0.22 - score * 0.006)
    move_timer += time.dt
    if move_timer >= interval:
        move_timer = 0.0
        step()


restart()
app.run()
