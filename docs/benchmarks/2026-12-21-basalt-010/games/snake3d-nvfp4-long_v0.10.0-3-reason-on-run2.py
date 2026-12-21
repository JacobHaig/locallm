from ursina import *
import random
import time

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.size = (1000, 750)

camera.position = (0, 24, -20)
camera.rotation = (58, 0, 0)

# board
floor = Entity(model='cube', scale=(GRID + 2, 0.2, GRID + 2), y=-0.1,
               color=color.rgb(45, 45, 55))

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.01, 0),
           color=color.rgb(85, 85, 95))
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.01, p),
           color=color.rgb(85, 85, 95))

wall_color = color.rgb(200, 80, 80)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -(GRID / 2 + 0.25)), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, GRID / 2 + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-(GRID / 2 + 0.25), 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(GRID / 2 + 0.25, 0.5, 0), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0), scale=3,
                      color=color.red, enabled=False)

def cell_pos(i, j):
    return (i - (GRID - 1) / 2, 0.5, j - (GRID - 1) / 2)

snake = []
segments = []
direction = (1, 0)
food_pos = None
score = 0
game_over = False
next_time = time.time()

def spawn_food():
    global food_pos
    free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in snake]
    if not free:
        return False
    food_pos = random.choice(free)
    food.position = cell_pos(*food_pos)
    return True

food = Entity(model='cube', scale=0.8, color=color.yellow)

def build_snake():
    for s in segments:
        destroy(s)
    segments.clear()
    snake.clear()
    start = GRID // 2
    for i in range(3):
        cell = (start - i, start)
        snake.append(cell)
        segments.append(Entity(model='cube', scale=0.9, color=color.green,
                               position=cell_pos(*cell)))

def move_interval():
    return max(0.07, 0.22 - 0.006 * score)

def update_direction():
    global direction
    if held_keys['w'] or held_keys['up arrow']:
        cand = (0, 1)
    elif held_keys['s'] or held_keys['down arrow']:
        cand = (0, -1)
    elif held_keys['a'] or held_keys['left arrow']:
        cand = (-1, 0)
    elif held_keys['d'] or held_keys['right arrow']:
        cand = (1, 0)
    else:
        return
    if cand != (-direction[0], -direction[1]):
        direction = cand

def step():
    global game_over, score, next_time
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])
    x, z = new_head
    if not (0 <= x < GRID and 0 <= z < GRID) or new_head in snake:
        game_over = True
        game_over_text.enabled = True
        return
    snake.insert(0, new_head)
    if new_head == food_pos:
        score += 1
        score_text.text = f'Score: {score}'
        segments.append(Entity(model='cube', scale=0.9, color=color.green,
                               position=cell_pos(*snake[-1])))
        if not spawn_food():
            game_over = True
            game_over_text.enabled = True
    else:
        snake.pop()
    for i, seg in enumerate(segments):
        seg.position = cell_pos(*snake[i])

def restart():
    global game_over, score, direction, next_time
    game_over = False
    score = 0
    direction = (1, 0)
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    build_snake()
    spawn_food()
    next_time = time.time() + move_interval()

build_snake()
spawn_food()

while True:
    if game_over:
        if held_keys['r']:
            restart()
    else:
        update_direction()
        now = time.time()
        if now >= next_time:
            step()
            next_time = now + move_interval()
    time.sleep(0.005)

app.run()
