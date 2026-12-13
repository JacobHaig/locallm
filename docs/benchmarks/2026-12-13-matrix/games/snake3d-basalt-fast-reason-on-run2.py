from ursina import *
import random

GRID = 20

app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False

# --- Scene setup ---
Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray, double_sided=True)

def wall(pos, scale):
    return Entity(model='cube', position=pos, scale=scale, color=color.gray)

wall((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1))
wall((0, 0.5, GRID / 2 + 0.5), (GRID + 2, 1, 1))
wall((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID + 2))
wall((GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID + 2))

camera.position = (0, 22, 20)
camera.look_at(Vec3(0, 0, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER - press R to restart',
                      position=(0, 0), anchor='center', scale=2,
                      color=color.red, visible=False)

# --- Game state ---
snake_cubes = []
snake = []
food = None
food_cell = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
alive = True
move_timer = 0.0
move_interval = 0.25


def cell_world(cell):
    return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


def spawn_food():
    global food, food_cell
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        game_over()
        return
    food_cell = random.choice(free)
    if food:
        food.destroy()
    food = Entity(model='cube', position=cell_world(food_cell), scale=0.8, color=color.red)


def game_over():
    global alive
    alive = False
    game_over_text.enabled = True


def reset():
    global snake, direction, next_direction, score, alive, move_interval, move_timer
    for e in snake_cubes:
        e.destroy()
    snake_cubes.clear()
    if food:
        food.destroy()
    snake = [(5, 10), (4, 10), (3, 10)]  # head first, moving +x
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    alive = True
    move_interval = 0.25
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    for cell in snake:
        snake_cubes.append(Entity(model='cube', position=cell_world(cell),
                                  scale=0.9, color=color.green))
    spawn_food()


def step():
    global direction, score, move_interval
    direction = next_direction
    new = (snake[0][0] + direction[0], snake[0][1] + direction[1])

    # wall collision
    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
        game_over()
        return

    # self collision (tail cell will move away unless we grow)
    body_to_check = snake if new == food_cell else snake[:-1]
    if new in body_to_check:
        game_over()
        return

    # add new head
    snake.insert(0, new)
    snake_cubes.insert(0, Entity(model='cube', position=cell_world(new),
                                 scale=0.9, color=color.green))

    if new == food_cell:
        score += 1
        score_text.text = 'Score: %d' % score
        move_interval = max(0.08, move_interval * 0.95)  # speed up gradually
        spawn_food()
    else:
        snake.pop()
        snake_cubes.pop().destroy()


def update():
    global move_timer
    if not alive:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step()
    if food:
        food.rotation_y += 90 * time.dt


DIRS = {
    'up arrow': (0, -1), 'w': (0, -1),
    'down arrow': (0, 1), 's': (0, 1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    global next_direction
    if key == 'r':
        reset()
        return
    if alive and key in DIRS:
        d = DIRS[key]
        # disallow 180-degree reversal
        if (d[0] + next_direction[0], d[1] + next_direction[1]) != (0, 0):
            next_direction = d


reset()
app.run()
