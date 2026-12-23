from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
Editor.camera.enabled = False
scene.color = color.rgb(35, 55, 35)

camera.position = (0, 24, -18)
camera.rotation_x = 52

# ---------- board ----------
ground = Entity(model='plane', scale=GRID + 2, color=color.hex('#2e7d32'),
                position=(0, -0.01, 0), texture=None)

wall_color = color.hex('#5d4037')
half = GRID / 2
Entity(model='cube', color=wall_color, position=(half + 0.5, 0.5, 0), scale=(1, 1, GRID + 2))
Entity(model='cube', color=wall_color, position=(-half - 0.5, 0.5, 0), scale=(1, 1, GRID + 2))
Entity(model='cube', color=wall_color, position=(0, 0.5, half + 0.5), scale=(GRID + 2, 1, 1))
Entity(model='cube', color=wall_color, position=(0, 0.5, -half - 0.5), scale=(GRID + 2, 1, 1))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.05), scale=2,
                 color=color.hex('#ff5252'), enabled=False)

def world_pos(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)

# ---------- game state ----------
snake = []
snake_entities = []
direction = (1, 0)
pending_dir = (1, 0)
food = None
food_entity = None
score = 0
alive = True
step_timer = 0.0

def spawn_food():
    global food, food_entity
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        return
    food = random.choice(free)
    if food_entity:
        food_entity.position = world_pos(food)
    else:
        food_entity = Entity(model='cube', color=color.red, scale=0.8,
                             position=world_pos(food))

def reset():
    global snake, snake_entities, direction, pending_dir, score, alive, step_timer
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    direction = (1, 0)
    pending_dir = (1, 0)
    score = 0
    alive = True
    step_timer = 0.0
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, cell in enumerate(snake):
        col = color.green if i == 0 else color.hex('#66bb6a')
        snake_entities.append(Entity(model='cube', color=col, scale=0.9,
                                     position=world_pos(cell)))
    spawn_food()
    score_text.text = f'Score: {score}'
    over_text.enabled = False

def set_dir(d):
    global pending_dir
    if d[0] == -direction[0] and d[1] == -direction[1]:
        return  # no reversing
    pending_dir = d

def step():
    global direction, score, alive
    direction = pending_dir
    head = snake[0]
    new = (head[0] + direction[0], head[1] + direction[1])
    x, z = new
    if not (0 <= x < GRID and 0 <= z < GRID) or new in snake[:-1]:
        alive = False
        over_text.enabled = True
        return
    snake.insert(0, new)
    if new == food:
        score += 1
        score_text.text = f'Score: {score}'
        snake_entities.append(Entity(model='cube', color=color.hex('#66bb6a'),
                                     scale=0.9, position=world_pos(snake[-1])))
        spawn_food()
    else:
        snake.pop()
    for e, cell in zip(snake_entities, snake):
        e.position = world_pos(cell)

def update():
    global step_timer
    if alive:
        step_timer += time.dt
        interval = max(0.06, 0.22 - score * 0.008)  # speed increases with score
        if step_timer >= interval:
            step_timer = 0.0
            step()
    if food_entity:
        food_entity.rotation_y += time.dt * 120

# ---------- controls ----------
def up_arrow():   set_dir((0, 1))
def w():         set_dir((0, 1))
def down_arrow(): set_dir((0, -1))
def s():         set_dir((0, -1))
def left_arrow(): set_dir((-1, 0))
def a():         set_dir((-1, 0))
def right_arrow(): set_dir((1, 0))
def d():         set_dir((1, 0))
def r():         reset()
def escape():    application.quit()

reset()
app.run()
