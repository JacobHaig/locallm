from ursina import *
import random
import math
from collections import deque

GRID = 20
OFF = (GRID - 1) / 2.0


def world_pos(cell):
    return Vec3(cell[0] - OFF, 0.5, cell[1] - OFF)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background.color = color.rgb(25, 25, 38)

# --- Camera looking down at an angle ---
camera.position = (0, 24, -18)
camera.rotation = (53, 0, 0)

# --- Board ---
floor = Entity(model='cube', scale=(GRID + 2, 0.5, GRID + 2), y=-0.25,
               texture='white_cube', color=color.rgb(70, 130, 70))
wall_color = color.rgb(120, 120, 135)
w = 1.0
walls = [
    Entity(model='cube', position=(0, 0.5, -(GRID / 2 + w / 2)), scale=(GRID + 2 * w, 1, w), color=wall_color),
    Entity(model='cube', position=(0, 0.5, (GRID / 2 + w / 2)), scale=(GRID + 2 * w, 1, w), color=wall_color),
    Entity(model='cube', position=(-(GRID / 2 + w / 2), 0.5, 0), scale=(w, 1, GRID), color=wall_color),
    Entity(model='cube', position=((GRID / 2 + w / 2), 0.5, 0), scale=(w, 1, GRID), color=wall_color),
]

# --- HUD ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD to steer', position=(-0.85, -0.45),
                 origin=(-0.5, 0.5), scale=1.1, color=color.rgb(200, 200, 200))
game_over_text = Text(text='', origin=(0, 0), scale=2.4, color=color.orange, enabled=False)
win_text = Text(text='YOU WIN!\nPress R to play again', origin=(0, 0), scale=2.4,
                color=color.cyan, enabled=False)

# --- Game state ---
snake_cells = []
snake_entities = []
direction = Vec2(1, 0)
dir_queue = deque()
food_cell = None
food = None
score = 0
alive = True
move_timer = 0.25


def speed():
    return max(0.08, 0.25 - score * 0.006)


def spawn_food():
    global food_cell, food
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake_cells]
    if not free:
        win_game()
        return
    food_cell = random.choice(free)
    if food is None:
        food = Entity(model='cube', scale=0.7, color=color.red)
    food.position = world_pos(food_cell)
    food.y = 0.6


def game_over():
    global alive
    alive = False
    for ent in snake_entities:
        ent.color = color.rgb(180, 40, 40)
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def win_game():
    global alive
    alive = False
    win_text.enabled = True


def reset():
    global snake_cells, snake_entities, direction, dir_queue
    global score, alive, move_timer, food_cell
    for ent in snake_entities:
        destroy(ent)
    snake_cells = []
    snake_entities = []
    direction = Vec2(1, 0)
    dir_queue.clear()
    score = 0
    alive = True
    move_timer = speed()
    game_over_text.enabled = False
    win_text.enabled = False
    score_text.text = 'Score: 0'
    start = GRID // 2
    for i in range(3):
        cell = (start - i, start)
        snake_cells.append(cell)
        ent = Entity(model='cube', position=world_pos(cell), scale=0.9,
                     color=color.lime if i == 0 else color.green)
        snake_entities.append(ent)
    spawn_food()


def queue_dir(dx, dy):
    if not alive:
        return
    last = dir_queue[-1] if dir_queue else direction
    if dx == -last.x and dy == -last.y:
        return
    if dx == last.x and dy == last.y:
        return
    if len(dir_queue) < 3:
        dir_queue.append(Vec2(dx, dy))


def step():
    global direction, move_timer, score
    if dir_queue:
        d = dir_queue.popleft()
        if not (d.x == -direction.x and d.y == -direction.y):
            direction = d
    head = snake_cells[-1]
    new = (head[0] + int(direction.x), head[1] + int(direction.y))
    if new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID:
        game_over()
        return
    ate = (new == food_cell)
    body_to_check = snake_cells if ate else snake_cells[:-1]
    if new in body_to_check:
        game_over()
        return
    if not ate:
        old = snake_entities.pop(0)
        destroy(old)
        snake_cells.pop(0)
    # previous head becomes body
    if snake_entities:
        snake_entities[-1].color = color.green
    snake_cells.append(new)
    snake_entities.append(Entity(model='cube', position=world_pos(new), scale=0.9,
                                 color=color.lime))
    if ate:
        score += 1
        score_text.text = 'Score: %d' % score
        spawn_food()
    move_timer = speed()


def update():
    if not alive:
        return
    if food is not None:
        food.rotation_y += time.dt * 120
        food.y = 0.6 + math.sin(time.time() * 4) * 0.15
    move_timer -= time.dt
    if move_timer <= 0:
        step()


def input(key):
    if key in ('up arrow', 'w'):
        queue_dir(0, 1)
    elif key in ('down arrow', 's'):
        queue_dir(0, -1)
    elif key in ('left arrow', 'a'):
        queue_dir(-1, 0)
    elif key in ('right arrow', 'd'):
        queue_dir(1, 0)
    elif key == 'r':
        reset()


reset()
app.run()
