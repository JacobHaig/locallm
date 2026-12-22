from ursina import *
import random
import math

GRID = 20


def cell_to_world(c):
    return Vec3(c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)


ursina = Ursina()
window.title = '3D Snake'
window.size = (1000, 800)
scene.background.color = color.rgb(18, 20, 30)

camera.position = (0, 26, -24)
camera.look_at(Vec3(0, 0, 3))

# board (checkerboard)
board = Entity(model='plane', scale=(GRID, 1, GRID),
               texture='checkerboard', texture_scale=(GRID / 2, GRID / 2),
               color=color.color(0, 0, 0.4), double_sided=True)

# walls
wall_color = color.rgb(90, 100, 130)


def make_wall(pos, scl):
    return Entity(model='cube', position=pos, scale=scl, color=wall_color)


make_wall((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1.5, 1))
make_wall((0, 0.5, GRID / 2 + 0.5), (GRID + 2, 1.5, 1))
make_wall((-GRID / 2 - 0.5, 0.5, 0), (1, 1.5, GRID))
make_wall((GRID / 2 + 0.5, 0.5, 0), (1, 1.5, GRID))

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white)
help_text = Text(text='WASD / Arrow keys to steer   -   R to restart',
                 position=(-0.85, -0.45), scale=1.1, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0), scale=3.5, origin=(0, 0),
                      color=color.orange, enabled=False)

# game state
snake_cells = []
segments = []
food_cell = None
food_entity = None
direction = (1, 0)
pending = []
score = 0
tick = 0.28
timer = 0.0
game_over = False


def spawn_food():
    global food_cell, food_entity
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in snake_cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.8, color=color.red,
                         position=cell_to_world(food_cell))


def end_game():
    global game_over, food_entity
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
    game_over_text.enabled = True


def reset():
    global snake_cells, segments, direction, pending
    global score, tick, timer, game_over, food_entity
    for s in segments:
        destroy(s)
    segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending = []
    score = 0
    tick = 0.28
    timer = 0.0
    game_over = False
    for i, c in enumerate(snake_cells):
        e = Entity(model='cube', scale=0.9, position=cell_to_world(c),
                   color=color.lime if i == 0 else color.green)
        segments.append(e)
    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False


def step():
    global direction, pending, score, tick, timer, game_over
    if pending:
        direction = pending.pop(0)

    hx, hy = snake_cells[0]
    nx, ny = hx + direction[0], hy + direction[1]

    # wall collision
    if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
        end_game()
        return

    eating = ((nx, ny) == food_cell)

    # self collision (tail cell frees up unless we grow)
    body = snake_cells if eating else snake_cells[:-1]
    if (nx, ny) in body:
        end_game()
        return

    # move
    snake_cells.insert(0, (nx, ny))
    segments[0].color = color.green  # old head becomes body
    segments.insert(0, Entity(model='cube', scale=0.9,
                              position=cell_to_world((nx, ny)),
                              color=color.lime))

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        tick = max(0.08, tick - 0.006)
        spawn_food()
    else:
        snake_cells.pop()
        destroy(segments.pop())


def input(key):
    global direction, pending
    dirs = {
        'up': (0, 1), 'w': (0, 1),
        'down': (0, -1), 's': (0, -1),
        'left': (-1, 0), 'a': (-1, 0),
        'right': (1, 0), 'd': (1, 0),
    }
    if key == 'r':
        reset()
        return
    if key in dirs and not game_over:
        d = dirs[key]
        last = pending[-1] if pending else direction
        opposite = (d[0] == -last[0] and d[1] == -last[1])
        if not opposite and d != last:
            pending.append(d)


def update():
    global timer
    if game_over:
        return
    if food_entity:
        food_entity.rotation_y += 120 * time.dt
        food_entity.y = 0.6 + math.sin(time.real_time * 4) * 0.15
    timer += time.dt
    if timer >= tick:
        timer = 0.0
        step()


reset()
ursina.run()
