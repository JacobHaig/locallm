from ursina import Ursina, Entity, Text, color, camera, keys
import random

GRID = 20
app = Ursina()

camera.position = (0, 22, -13)
camera.rotation_x = 55

board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, position=(0, -0.5, 0))
border_color = color.gray
for i in range(GRID + 1):
    pass
# border walls (visual)
wall_h = 0.6
wall_t = 0.4
Entity(model='cube', scale=(GRID + 1, wall_h, wall_t), color=border_color, position=(0, 0, -GRID/2 - 0.2))
Entity(model='cube', scale=(GRID + 1, wall_h, wall_t), color=border_color, position=(0, 0, GRID/2 + 0.2))
Entity(model='cube', scale=(wall_t, wall_h, GRID + 1), color=border_color, position=(-GRID/2 - 0.2, 0, 0))
Entity(model='cube', scale=(wall_t, wall_h, GRID + 1), color=border_color, position=(GRID/2 + 0.2, 0, 0))

score_text = Text(text='Score: 0', position=(-8, 1.5, -9.5), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 1.5, 0), scale=3, color=color.red, visible=False)

food_entity = Entity(model='cube', color=color.red, scale=0.7)

snake_entities = []
snake = []
dir = (1, 0)
queued_dir = (1, 0)
food_pos = (0, 0)
score = 0
game_over = False
step_timer = 0.0


def cell_pos(cell):
    x, z = cell
    return (x - (GRID - 1) / 2, 0, z - (GRID - 1) / 2)


def free_cells():
    occupied = set(snake)
    return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]


def spawn_food():
    global food_pos
    cells = free_cells()
    food_pos = random.choice(cells)
    food_entity.position = cell_pos(food_pos)
    food_entity.visible = True


def update_snake_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', color=color.lime, scale=0.9, position=cell_pos(snake[-1]))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for i, (e, cell) in enumerate(zip(snake_entities, snake)):
        e.position = cell_pos(cell)
        e.color = color.yellow if i == 0 else color.lime


def reset():
    global snake, dir, queued_dir, score, game_over, step_timer, snake_entities
    for e in snake_entities:
        e.destroy()
    snake_entities = []
    snake = [(9, 9), (8, 9), (7, 9)]
    dir = (1, 0)
    queued_dir = (1, 0)
    score = 0
    game_over = False
    step_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()
    update_snake_entities()


def interval():
    return max(0.06, 0.18 - score * 0.006)


def move():
    global snake, dir, score, game_over
    dir = queued_dir
    hx, hz = snake[0]
    nx, nz = hx + dir[0], hz + dir[1]
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in snake:
        game_over = True
        game_over_text.visible = True
        return
    snake.insert(0, (nx, nz))
    if (nx, nz) == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
    update_snake_entities()


def key_pressed(key):
    global queued_dir, game_over
    if key == keys.r:
        reset()
        return
    if game_over:
        return
    new_dir = None
    if key in (keys.left, keys.a):
        new_dir = (-1, 0)
    elif key in (keys.right, keys.d):
        new_dir = (1, 0)
    elif key in (keys.up, keys.w):
        new_dir = (0, 1)
    elif key in (keys.down, keys.s):
        new_dir = (0, -1)
    if new_dir is not None:
        if new_dir != (-queued_dir[0], -queued_dir[1]):
            queued_dir = new_dir


def update():
    global step_timer
    food_entity.rotation_y += 0.05
    if game_over:
        return
    step_timer += 1 / 60
    if step_timer >= interval():
        step_timer = 0.0
        move()


reset()
app.run()
