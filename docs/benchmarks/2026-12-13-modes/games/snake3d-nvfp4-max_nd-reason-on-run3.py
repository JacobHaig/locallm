from ursina import *
import random
import math

GRID = 20


def to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -22)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

# lighting
DirectionalLight(y=200, rotation=(50, -30, 0), shadows=True)

# board
Entity(model='cube', color=rgb(35, 60, 35), scale=(GRID, 1, GRID),
       y=-0.5, collider=None)
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.02, 0),
           color=color.gray(0.25), collider=None)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, p),
           color=color.gray(0.25), collider=None)

# walls
wall_color = rgb(70, 70, 95)
Entity(model='cube', scale=(GRID + 1, 1.4, 0.5),
       position=(0, 0.2, -GRID / 2 - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.4, 0.5),
       position=(0, 0.2, GRID / 2 + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1.4, GRID + 1),
       position=(-GRID / 2 - 0.25, 0.2, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.4, GRID + 1),
       position=(GRID / 2 + 0.25, 0.2, 0), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white)
hint_text = Text(text='Arrow keys / WASD to steer', position=(-0.85, -0.45),
                 scale=1.2, color=color.gray(0.8))
game_over_text = None

# game state
direction = Vec2(1, 0)
pending_dir = Vec2(1, 0)
snake_cells = []
snake_parts = []
food_cell = None
food_entity = None
score = 0
alive = True
step_time = 0.18
step_timer = 0.0


def add_part(is_head=False):
    e = Entity(model='cube', scale=0.9, color=rgb(80, 220, 80) if is_head
               else rgb(40, 160, 60))
    snake_parts.append(e)
    if not is_head:
        pass


def spawn_food():
    global food_entity, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        end_game('You Win!')
        return
    food_cell = random.choice(free)
    if food_entity:
        food_entity.destroy()
    food_entity = Entity(model='cube', scale=0.8, color=rgb(230, 60, 60),
                         position=to_world(*food_cell))

    def bob():
        if food_entity:
            food_entity.rotation_y += time.dt * 120
            food_entity.y = 0.55 + math.sin(time.time() * 5) * 0.12

    food_entity.update = bob


def new_game():
    global snake_cells, snake_parts, direction, pending_dir, score
    global alive, step_time, step_timer, game_over_text
    for e in snake_parts:
        e.destroy()
    if food_entity:
        food_entity.destroy()
    if game_over_text:
        game_over_text.destroy()
        game_over_text = None
    snake_cells = [(10, 10), (9, 10), (8, 10)]
    snake_parts = []
    direction = Vec2(1, 0)
    pending_dir = Vec2(1, 0)
    score = 0
    alive = True
    step_time = 0.18
    step_timer = 0.0
    score_text.text = 'Score: 0'
    for i, cell in enumerate(snake_cells):
        e = Entity(model='cube', scale=0.9,
                   color=rgb(80, 220, 80) if i == 0 else rgb(40, 160, 60),
                   position=to_world(*cell))
        snake_parts.append(e)
    spawn_food()


def end_game(message='Game Over'):
    global alive, game_over_text
    if not alive:
        return
    alive = False
    for e in snake_parts:
        e.color = rgb(160, 60, 60)
    if food_entity:
        food_entity.destroy()
        food_entity = None
    game_over_text = Text(
        text=f'{message}!\nScore: {score}\nPress R to restart',
        origin=(0, 0), position=(0, 0), scale=2.5, color=color.red)


def game_step():
    global food_cell, score, step_time, alive
    if pending_dir != direction * -1:
        direction = pending_dir

    hx, hz = snake_cells[0]
    new_head = (hx + int(direction.x), hz + int(direction.y))
    x, z = new_head
    eating = (new_head == food_cell)
    body = snake_cells if eating else snake_cells[:-1]

    if x < 0 or x >= GRID or z < 0 or z >= GRID or new_head in body:
        end_game()
        return

    snake_cells.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        e = Entity(model='cube', scale=0.9, color=rgb(80, 220, 80))
        snake_parts.insert(0, e)
        if snake_parts[1]:
            snake_parts[1].color = rgb(40, 160, 60)
        step_time = max(0.06, 0.18 - score * 0.004)
        spawn_food()
        if not alive:
            return
    else:
        snake_cells.pop()
        snake_parts.pop().destroy()

    for i, ent in enumerate(snake_parts):
        ent.position = to_world(*snake_cells[i])


def update_direction():
    global pending_dir
    if held_keys['up arrow'] or held_keys['w']:
        pending_dir = Vec2(0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        pending_dir = Vec2(0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        pending_dir = Vec2(-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        pending_dir = Vec2(1, 0)


def input(key):
    if key == 'r' and not alive:
        new_game()


def custom_update():
    global step_timer
    if not alive:
        return
    update_direction()
    step_timer += time.dt
    while step_timer >= step_time and alive:
        step_timer -= step_time
        game_step()


new_game()
app.run()
