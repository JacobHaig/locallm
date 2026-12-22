from ursina import *
import random

GRID = 20


def grid_to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + +0.5 - 1)


def gw(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 24, 26)
camera.rotation_x = 52
camera.fov = 55

# ---------- Board ----------
board = Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.2,
               color=color.rgb(46, 100, 46), collider=None)

# checker pattern tiles for depth
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(1, 0.05, 1),
                   position=Vec3(gw(x, z).x, 0.03, gw(x, z).z),
                   color=color.rgb(56, 115, 56), collider=None)

# walls
wall_color = color.rgb(90, 60, 40)
wall_h = 1.0
walls = [
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5),
           position=(0, wall_h / 2, -GRID / 2 - 0.25), color=wall_color),
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5),
           position=(0, wall_h / 2, GRID / 2 + 0.25), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1),
           position=(-GRID / 2 - 0.25, wall_h / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1),
           position=(GRID / 2 + 0.25, wall_h / 2, 0), color=wall_color),
]

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=1.4,
                  color=color.white, parent=camera.ui)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.0,
                  color=color.gray, parent=camera.ui)
gameover_text = Text(text='GAME OVER\n\nPress  R  to restart',
                     origin=(0, 0), position=(0, 0), scale=2.2,
                     color=color.red, parent=camera.ui)
gameover_text.enabled = False

# ---------- Game state ----------
snake = []
snake_entities = []
direction = Vec3(1, 0, 0)
pending_direction = Vec3(1, 0, 0)
food = None
food_entity = None
score = 0
game_over = False
tick_time = 0.20
tick_timer = 0.0


def make_segment_entity(pos_tuple, is_head=False):
    ent = Entity(model='cube', scale=0.9,
                 position=gw(pos_tuple[0], pos_tuple[1]),
                 color=color.rgb(60, 200, 80) if is_head else color.rgb(40, 160, 70),
                 collider=None)
    return ent


def spawn_food():
    global food, food_entity
    if food_entity:
        destroy(food_entity)
    occupied = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in occupied]
    if not free:
        return
    food = random.choice(free)
    food_entity = Entity(model='cube', scale=0.8,
                         position=Vec3(gw(*food).x, 0.6, gw(*food).z),
                         color=color.rgb(230, 60, 60), collider=None)


def update_hud():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {1.0 / tick_time:.1f} steps/s'


def reset_game():
    global snake, snake_entities, direction, pending_direction
    global food, food_entity, score, game_over, tick_time, tick_timer
    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2 - 1, GRID // 2),
             (GRID // 2 - 2, GRID // 2)]
    direction = Vec3(1, 0, 0)
    pending_direction = Vec3(1, 0, 0)
    snake_entities = [make_segment_entity(snake[0], is_head=True)]
    for i in range(1, len(snake)):
        snake_entities.append(make_segment_entity(snake[i]))
    food = None
    food_entity = None
    score = 0
    game_over = False
    tick_time = 0.20
    tick_timer = 0.0
    gameover_text.enabled = False
    spawn_food()
    update_hud()


def end_game():
    global game_over
    game_over = True
    gameover_text.enabled = True


def step():
    global snake, snake_entities, direction, pending_direction
    global food, food_entity, score, tick_time

    direction = pending_direction
    head = (snake[0][0] + int(direction.x),
            snake[0][1] + int(direction.z))

    # wall collision
    if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID:
        end_game()
        return

    # self collision (tail cell will move away unless we eat,
    # so exclude it for simplicity)
    if head in snake[:-1]:
        end_game()
        return

    snake.insert(0, head)
    new_head_ent = make_segment_entity(snake[0], is_head=True)
    snake_entities.insert(0, new_head_ent)

    if head == food:
        score += 1
        # speed increases gradually
        tick_time = max(0.06, 0.20 - score * 0.006)
        spawn_food()
        update_hud()
    else:
        snake.pop()
        tail_ent = snake_entities.pop()
        destroy(tail_ent)

    # recolor head/tail
    for i, e in enumerate(snake_entities):
        e.color = (color.rgb(60, 220, 90) if i == 0
                   else color.rgb(40, 160, 70))


def input(key):
    key_map = {
        'up': Vec3(0, 0, -1), 'w': Vec3(0, 0, -1),
        'down': Vec3(0, 0, 1), 's': Vec3(0, 0, 1),
        'left': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
        'right': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
    }
    if key in key_map:
        new_dir = key_map[key]
        # prevent 180-degree reversal
        if new_dir != -direction:
            global pending_direction
            pending_direction = new_dir
    if key == 'r' and game_over:
        reset_game()


def update():
    global tick_timer
    # animate food
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 120
        food_entity.rotation_x += time.dt * 60
        food_entity.y = 0.6 + sin(time.time() * 4) * 0.1

    if game_over:
        return

    tick_timer += time.dt
    if tick_timer >= tick_time:
        tick_timer = 0.0
        step()


reset_game()
app.run()
