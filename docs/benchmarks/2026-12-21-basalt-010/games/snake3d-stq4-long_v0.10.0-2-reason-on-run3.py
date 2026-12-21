from ursina import *
import random

GRID = 20
HALF = GRID / 2.0

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- Scene ----------------
camera.position = (0, 20, 18)
camera.look_at(Vec3(0, 0, 0))

Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
       color=color.rgb(25, 45, 25), collider=None)

# grid lines
verts = []
for i in range(GRID + 1):
    v = -HALF + i
    verts.extend([Vec3(v, 0.01, -HALF), Vec3(v, 0.01, HALF),
                  Vec3(-HALF, 0.01, v), Vec3(HALF, 0.01, v)])
Entity(model=Mesh(vertices=verts, mode='line'), color=color.rgba(255, 255, 255, 40),
       collider=None)

# border walls
wall_mat = color.rgb(70, 70, 90)
Entity(model='cube', scale=(GRID + 1, 0.6, 0.5), position=(0, 0.3, -HALF - 0.25), color=wall_mat, collider=None)
Entity(model='cube', scale=(GRID + 1, 0.6, 0.5), position=(0, 0.3, HALF + 0.25), color=wall_mat, collider=None)
Entity(model='cube', scale=(0.5, 0.6, GRID + 1), position=(-HALF - 0.25, 0.3, 0), color=wall_mat, collider=None)
Entity(model='cube', scale=(0.5, 0.6, GRID + 1), position=(HALF + 0.25, 0.3, 0), color=wall_mat, collider=None)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.6, color=color.white)
hint_text = Text(text='WASD / Arrow keys to steer', position=(0.87, 0.45),
                 scale=1.2, origin=(1, 0), color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                      color=color.red, enabled=False)

# ---------------- Game state ----------------
snake_cells = []
snake_entities = []
cells_set = set()
direction = Vec3(1, 0, 0)
pending_dir = direction
food = None
food_cell = None
score = 0
alive = True
acc = 0.0


def cell_to_world(cx, cz):
    return Vec3(cx + 0.5 - HALF, 0.5, cz + 0.5 - HALF)


def add_segment(cx, cz, col):
    return Entity(model='cube', scale=0.9, position=cell_to_world(cx, cz),
                  color=col, collider=None)


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(-int(HALF), int(HALF))
            for z in range(-int(HALF), int(HALF))
            if (x, z) not in cells_set]
    if not free:
        end_game(win=True)
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=cell_to_world(*food_cell),
                  color=color.red, collider=None)


def end_game(win=False):
    global alive
    alive = False
    if win:
        game_over_text.text = 'You WIN!\nPress R to restart'
    else:
        game_over_text.text = 'Game Over!\nPress R to restart'
    game_over_text.enabled = True
    hint_text.enabled = False


def start_game():
    global snake_cells, snake_entities, cells_set, direction, pending_dir
    global score, alive, food, food_cell, acc

    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)

    snake_entities = []
    snake_cells = [(-2, 0), (-3, 0), (-4, 0)]
    cells_set = set(snake_cells)
    for (x, z) in snake_cells:
        snake_entities.append(add_segment(x, z, color.lime))

    direction = Vec3(1, 0, 0)
    pending_dir = direction
    score = 0
    alive = True
    acc = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    hint_text.enabled = True
    spawn_food()


def move_snake():
    global direction, pending_dir, score, food, food_cell

    direction = pending_dir
    head = snake_cells[0]
    new = (head[0] + int(direction.x), head[1] + int(direction.z))

    # wall collision
    if not (-HALF <= new[0] < HALF and -HALF <= new[1] < HALF):
        end_game()
        return

    will_eat = (new == food_cell)

    # self collision (tail cell is free if not eating)
    body = cells_set if will_eat else (cells_set - {snake_cells[-1]})
    if new in body:
        end_game()
        return

    shade = color.lime if len(snake_cells) % 2 == 0 else color.green
    snake_entities.insert(0, add_segment(new[0], new[1], shade if new != head else color.lime))
    snake_entities[0].color = color.rgb(120, 255, 120)  # brighter head
    snake_cells.insert(0, new)
    cells_set.add(new)

    if will_eat:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        food = None
        spawn_food()
    else:
        old = snake_cells.pop()
        cells_set.discard(old)
        destroy(snake_entities.pop())


def update():
    global pending_dir, acc

    if food and alive:
        food.rotation.y += time.dt * 120
        food.position.y = 0.5 + abs(sin(time.time() * 4)) * 0.25

    if not alive:
        if held_keys['r']:
            start_game()
        return

    nd = None
    if held_keys['up arrow'] or held_keys['w']:
        nd = Vec3(0, 0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        nd = Vec3(0, 0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        nd = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        nd = Vec3(1, 0, 0)

    if nd and (nd.x != -direction.x or nd.z != -direction.z):
        pending_dir = nd

    acc += time.dt
    interval = max(0.07, 0.18 - score * 0.004)
    if acc >= interval:
        acc = 0.0
        move_snake()


start_game()
app.run()
