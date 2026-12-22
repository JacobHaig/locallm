from ursina import *
import random

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 45)

GRID = 20
OFF = GRID / 2 - 0.5

# --- Camera ---
camera.position = (0, 26, 17)
camera.rotation = (56, 0, 0)
camera.fov = 55

# --- Board ---
Entity(model='cube', scale=(GRID + 2, 0.4, GRID + 2), y=-0.2,
       color=color.rgb(70, 45, 28))
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(i - OFF, 0.02, j - OFF),
                   color=color.rgb(45, 135, 65))

wc = color.rgb(130, 85, 50)
Entity(model='cube', scale=(GRID + 2, 1, 0.5), position=(0, 0.3, -(OFF + 0.75)), color=wc)
Entity(model='cube', scale=(GRID + 2, 1, 0.5), position=(0, 0.3, OFF + 0.75), color=wc)
Entity(model='cube', scale=(0.5, 1, GRID + 2), position=(-(OFF + 0.75), 0.3, 0), color=wc)
Entity(model='cube', scale=(0.5, 1, GRID + 2), position=(OFF + 0.75, 0.3, 0), color=wc)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
msg_text = Text(text='', position=(0, 0), anchor='center', scale=2.2,
                color=color.orange)

# --- Game state ---
snake = []
snake_entities = []
food_entity = None
food_pos = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
move_interval = 0.18
timer = 0.0
game_over = False


def world_pos(cell):
    return (cell[0] - OFF, 0.5, cell[1] - OFF)


def make_segment(cell, is_head=False):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               position=world_pos(cell),
               color=color.rgb(60, 220, 90) if is_head else color.rgb(30, 160, 70))
    return e


def spawn_food():
    global food_entity, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.8, position=world_pos(food_pos),
                             color=color.rgb(255, 200, 40))
    else:
        food_entity.position = world_pos(food_pos)


def reset_game():
    global snake, snake_entities, food_entity, direction, pending_direction
    global score, move_interval, timer, game_over
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    snake_entities = [make_segment(c, i == 0) for i, c in enumerate(snake)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    move_interval = 0.18
    timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    msg_text.text = 'Arrow keys / WASD to steer!'
    spawn_food()


def end_game():
    global game_over
    game_over = True
    msg_text.text = 'GAME OVER\nScore: %d\nPress R to restart' % score


def update(dt):
    global direction, pending_direction, timer
    if game_over:
        return

    if food_entity:
        food_entity.rotation_y += 90 * dt

    timer += dt
    if timer < move_interval:
        return
    timer = 0.0

    direction = pending_direction
    head = snake[-1]
    nxt = (head[0] + direction[0], head[1] + direction[1])

    # wall collision
    if not (0 <= nxt[0] < GRID and 0 <= nxt[1] < GRID):
        end_game()
        return

    grows = (nxt == food_pos)
    body_to_check = snake if grows else snake[:-1]
    if nxt in body_to_check:
        end_game()
        return

    # move forward
    snake.append(nxt)
    new_seg = make_segment(nxt, is_head=True)
    if len(snake_entities) > 1:
        snake_entities[-1].color = color.rgb(30, 160, 70)
    if snake_entities:
        snake_entities[0].color = color.rgb(30, 160, 70)
    snake_entities.append(new_seg)

    if grows:
        score += 1
        score_text.text = 'Score: %d' % score
        move_interval = max(0.07, move_interval * 0.95)
        spawn_food()
    else:
        snake.pop(0)
        old = snake_entities.pop(0)
        destroy(old)


def input(key):
    global pending_direction
    dirs = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key == 'r' and game_over:
        reset_game()
        return
    if game_over or key not in dirs:
        return
    d = dirs[key]
    if d == direction:
        return
    if d[0] == -direction[0] and d[1] == -direction[1]:
        return
    pending_direction = d


reset_game()
app.run()
